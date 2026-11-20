# Bütün yöntemlerin ortak kullandığı veri sınıfları.
# Bu dosya projedeki başka hiçbir modülü import etmez (README'deki kural).

from dataclasses import dataclass, field


@dataclass
class Document:
    doc_id: str
    text: str
    category: str = ""  # yapisal / duz / karma
    metadata: dict = field(default_factory=dict)


@dataclass
class Chunk:
    doc_id: str
    chunk_id: str
    text: str
    # Parçanın özgün metindeki yeri: doc.text[start_char:end_char] == text
    # Değerlendirme kanıt konumlarıyla bu aralıkları karşılaştırdığı için zorunlu.
    start_char: int
    end_char: int
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.start_char < 0 or self.end_char < self.start_char:
            raise ValueError(
                f"Geçersiz chunk konumu: start_char={self.start_char}, end_char={self.end_char}"
            )
        if len(self.text) != self.end_char - self.start_char:
            raise ValueError(
                f"Chunk metninin uzunluğu ({len(self.text)}) konum aralığıyla "
                f"({self.end_char - self.start_char}) uyuşmuyor"
            )
