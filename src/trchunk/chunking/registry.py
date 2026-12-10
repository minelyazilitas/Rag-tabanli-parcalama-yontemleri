# Yöntemleri isimle oluşturmak için kayıt.
# Yeni bir yöntem eklerken sınıfın üstüne @register("C1") yazmak yeterli:
#
#     @register("C1")
#     class FixedChunker(BaseChunker):
#         ...
#
# Sonra her yerden: get_chunker("C1", chunk_size=512, overlap=0.1)

from trchunk.chunking.base import BaseChunker

_CHUNKERS = {}


def register(name):
    def decorator(cls):
        key = name.lower()
        if key in _CHUNKERS:
            raise ValueError(f"'{name}' adıyla zaten bir yöntem kayıtlı")
        if not issubclass(cls, BaseChunker):
            raise TypeError(f"{cls.__name__} BaseChunker'dan türemeli")
        cls.name = name
        _CHUNKERS[key] = cls
        return cls

    return decorator


def chunker_class(name) -> type[BaseChunker]:
    key = name.lower()
    if key not in _CHUNKERS:
        raise ValueError(f"Bilinmeyen yöntem: '{name}'. Kayıtlı yöntemler: {available_chunkers()}")
    return _CHUNKERS[key]


def get_chunker(name, **kwargs) -> BaseChunker:
    return chunker_class(name)(**kwargs)


def available_chunkers():
    return sorted(cls.name for cls in _CHUNKERS.values())
