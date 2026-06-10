from infrastructure.storage.sqlite_metadata import SQLiteMetadataRepository

def get_repository():
    global _repository
    if _repository is None:
        if settings.STORAGE_BACKEND == "s3":
            _repository = S3DocumentRepository()
        elif settings.STORAGE_BACKEND == "local":
            _repository = SQLiteMetadataRepository()  # Use SQLite + local files
        else:
            raise ValueError(f"Unknown storage backend: {settings.STORAGE_BACKEND}")
    return _repository