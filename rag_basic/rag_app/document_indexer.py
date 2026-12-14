"""Document replacement and recovery utilities."""

import numpy as np
from uuid import uuid4

class ReplacementRecoveryError(RuntimeError):
    """Replacement failed and recovery was not verified."""

def get_records(collection, **kwargs):

    data = collection.get(
        include=[
            "documents",
            "metadatas",
            "embeddings",
        ],
        **kwargs,
    )

    return {
        record_id: {
            "document": data["documents"][i],
            "metadata": data["metadatas"][i],
            "embedding": np.asarray(
                data["embeddings"][i]
            ).tolist(),
        }
        for i, record_id in enumerate(data["ids"])
    }

def records_equal(first, second):

    if set(first) != set(second):
        return False

    return all(
        first[i]["document"]
        == second[i]["document"]
        and first[i]["metadata"]
        == second[i]["metadata"]
        and np.array_equal(
            first[i]["embedding"],
            second[i]["embedding"],
        )
        for i in first
    )

def write_records(collection, records, method):

    if not records:
        return

    ids = list(records)

    getattr(collection, method)(
        ids=ids,
        documents=[
            records[i]["document"]
            for i in ids
        ],
        metadatas=[
            records[i]["metadata"]
            for i in ids
        ],
        embeddings=[
            records[i]["embedding"]
            for i in ids
        ],
    )

def safe_replace(
    collection,
    embeddings,
    source,
    chunks,
):

    if not chunks:
        raise ValueError(
            "Replacement chunks cannot be empty."
        )

    texts = []
    metadatas = []

    for chunk in chunks:

        if not isinstance(
            chunk.page_content, str
        ) or not chunk.page_content.strip():

            raise ValueError(
                "Replacement contains empty text."
            )

        metadata = dict(chunk.metadata)

        if metadata.get("source") != source:

            raise ValueError(
                "Replacement source mismatch."
            )

        texts.append(chunk.page_content)
        metadatas.append(metadata)


    old_records = get_records(
        collection,
        where={"source": source},
    )

    vectors = embeddings.embed_documents(texts)

    if len(vectors) != len(texts):

        raise ValueError(
            "Embedding count mismatch."
        )

    normalized = []

    expected_dimension = None

    if old_records:

        dimensions = {
            len(record["embedding"])
            for record in old_records.values()
        }

        if len(dimensions) != 1:

            raise ValueError(
                "Existing embedding dimensions differ."
            )

        expected_dimension = dimensions.pop()


    for vector in vectors:

        array = np.asarray(
            vector,
            dtype=np.float32,
        )

        if array.ndim != 1 or array.size == 0:

            raise ValueError(
                "Invalid embedding shape."
            )

        if not np.isfinite(array).all():

            raise ValueError(
                "Embedding contains non-finite values."
            )

        if expected_dimension is None:

            expected_dimension = array.size

        if array.size != expected_dimension:

            raise ValueError(
                "Embedding dimension mismatch."
            )

        normalized.append(array.tolist())


    new_ids = [
        str(uuid4())
        for _ in texts
    ]

    if get_records(
        collection,
        ids=new_ids,
    ):

        raise RuntimeError(
            "Replacement ID collision."
        )


    staged = {
        record_id: {
            "document": texts[i],
            "metadata": metadatas[i],
            "embedding": normalized[i],
        }
        for i, record_id in enumerate(new_ids)
    }


    try:

        write_records(
            collection,
            staged,
            "add",
        )

        actual_staged = get_records(
            collection,
            ids=new_ids,
        )

        if not records_equal(
            staged,
            actual_staged,
        ):

            raise RuntimeError(
                "Staged record verification failed."
            )

        current_old = (
            get_records(
                collection,
                ids=list(old_records),
            )
            if old_records
            else {}
        )

        if not records_equal(
            old_records,
            current_old,
        ):

            raise RuntimeError(
                "Existing records changed during staging."
            )

        if old_records:

            collection.delete(
                ids=list(old_records)
            )

        final_records = get_records(
            collection,
            where={"source": source},
        )

        if not records_equal(
            staged,
            final_records,
        ):

            raise RuntimeError(
                "Final replacement verification failed."
            )

    except Exception as original_error:

        try:

            # Restore originals before removing replacements.

            if old_records:

                write_records(
                    collection,
                    old_records,
                    "upsert",
                )

                restored = get_records(
                    collection,
                    ids=list(old_records),
                )

                if not records_equal(
                    old_records,
                    restored,
                ):

                    raise RuntimeError(
                        "Original restoration failed."
                    )

            collection.delete(ids=new_ids)

            recovered = get_records(
                collection,
                where={"source": source},
            )

            if not records_equal(
                old_records,
                recovered,
            ):

                raise RuntimeError(
                    "Recovery verification failed."
                )

        except Exception as recovery_error:

            raise ReplacementRecoveryError(
                "Document replacement failed and "
                "original records could not be verified. "
                "Administrator review is required."
            ) from recovery_error

        raise original_error

    return len(new_ids)

class BatchCollection:

    def __init__(self, collection, batch_size):

        if type(batch_size) is not int or batch_size < 1:

            raise ValueError(
                "Invalid database batch size."
            )

        self.collection = collection
        self.batch_size = batch_size

        self.events = {
            "add": [],
            "upsert": [],
            "delete": [],
            "get": [],
        }


    def batches(self, ids):

        for start in range(
            0,
            len(ids),
            self.batch_size,
        ):

            yield start, start + self.batch_size


    def write(self, method, **kwargs):

        ids = kwargs["ids"]

        for start, end in self.batches(ids):

            batch = {
                key: value[start:end]
                for key, value in kwargs.items()
            }

            self.events[method].append(
                len(batch["ids"])
            )

            getattr(
                self.collection,
                method,
            )(**batch)


    def add(self, **kwargs):

        return self.write("add", **kwargs)


    def upsert(self, **kwargs):

        return self.write("upsert", **kwargs)


    def delete(self, ids):

        for start, end in self.batches(ids):

            batch = ids[start:end]

            self.events["delete"].append(
                len(batch)
            )

            self.collection.delete(ids=batch)


    def get(self, **kwargs):

        ids = kwargs.get("ids")

        if ids is None:

            return self.collection.get(
                **kwargs
            )

        if len(ids) <= self.batch_size:

            self.events["get"].append(
                len(ids)
            )

            return self.collection.get(
                **kwargs
            )

        merged = {
            "ids": [],
            "documents": [],
            "metadatas": [],
            "embeddings": [],
        }

        for start, end in self.batches(ids):

            batch_kwargs = dict(kwargs)

            batch_kwargs["ids"] = ids[start:end]

            self.events["get"].append(
                len(batch_kwargs["ids"])
            )

            result = self.collection.get(
                **batch_kwargs
            )

            for key in merged:

                values = result.get(key)

                if values is not None:

                    merged[key].extend(
                        list(values)
                    )

        return merged

class DimensionCheckedEmbeddings:

    def __init__(self, collection, provider):

        self.collection = collection
        self.provider = provider


    def embed_documents(self, texts):

        sample = self.collection.get(
            limit=1,
            include=["embeddings"],
        )

        expected_dimension = None

        if sample["ids"]:

            vectors = sample.get("embeddings")

            if vectors is None or len(vectors) != 1:

                raise ValueError(
                    "Collection embedding unavailable."
                )

            expected_dimension = len(
                vectors[0]
            )

        vectors = self.provider.embed_documents(
            texts
        )

        if expected_dimension is not None:

            for vector in vectors:

                array = np.asarray(
                    vector,
                    dtype=np.float32,
                )

                if (
                    array.ndim != 1
                    or array.size != expected_dimension
                ):

                    raise ValueError(
                        "Collection embedding dimension mismatch."
                    )

        return vectors

def replace_document(vector_store, embeddings, source, chunks):
    """Replace indexed document chunks using validated adapters."""

    collection = vector_store._collection

    batch_size = vector_store._client.get_max_batch_size()

    adapter = BatchCollection(
        collection,
        batch_size=batch_size,
    )

    checked_embeddings = DimensionCheckedEmbeddings(
        collection,
        embeddings,
    )

    return safe_replace(
        adapter,
        checked_embeddings,
        source,
        chunks,
    )
