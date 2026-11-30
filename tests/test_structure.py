"""Yapı tanıma ve özgün kaynak konumları için sentetik örnekler."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from trchunk.core import Document
from trchunk.text.structure import parse_structure


def parse(text):
    return parse_structure(Document(doc_id="örnek", text=text))


def assert_source_tree(text, root):
    """Çocuklar kapsanmalı; kendi blokları kaynağı birebir yeniden kurmalı."""
    assert root.start_char == 0
    assert root.end_char == len(text)
    blocks = list(root.iter_blocks())
    assert "".join(text[n.start_char:n.content_end_char] for n in blocks) == text
    cursor = 0
    for block in blocks:
        assert block.start_char == cursor
        cursor = block.content_end_char
    assert cursor == len(text)
    for node in root.iter_nodes():
        assert 0 <= node.start_char <= node.content_end_char <= node.end_char <= len(text)
        previous = node.content_end_char
        for child in node.children:
            assert previous <= child.start_char < child.end_char <= node.end_char
            previous = child.end_char


def test_yonetmelik_agaci_ve_es_duzey_dugumlerin_kapanmasi():
    text = (
        "BİRİNCİ BÖLÜM\nAmaç ve Kapsam\n\n"
        "MADDE 1- Amaç\n(1) Bu yönetmelik öğrencileri kapsar.\n"
        "a) Başvuru yapılır.\nDevam satırı.\nb) Belge sunulur.\n"
        "(2) Başvuru incelenir.\nMADDE 2 – Kapsam\n(1) Yeni hüküm.\n"
        "İKİNCİ BÖLÜM\nMADDE 3- Son hüküm.\n"
    )
    root = parse(text)
    first, second = root.children
    assert first.kind == second.kind == "heading"
    assert [n.kind for n in first.children] == ["paragraph", "article", "article"]
    article = first.children[1]
    assert [n.kind for n in article.children] == ["clause", "clause"]
    assert [n.kind for n in article.children[0].children] == ["subclause", "subclause"]
    assert "Devam satırı." in text[article.children[0].children[0].start_char:article.children[0].children[0].content_end_char]
    assert article.end_char == text.index("MADDE 2")
    assert first.end_char == text.index("İKİNCİ BÖLÜM")
    assert second.children[0].kind == "article"
    assert_source_tree(text, root)


def test_teknik_raporda_numarali_baslik_duzeyleri():
    text = (
        "1. GİRİŞ\nGiriş paragrafı.\n\n"
        "1.1 Yöntem\nBirinci satır.\nİkinci satır.\n\n"
        "1.1.1\nAlt bölüm.\n1.2 Sonuç\nSonuç metni.\n2. BULGULAR\nSon."
    )
    root = parse(text)
    intro, findings = root.children
    assert intro.level == findings.level == 1
    assert [n.level for n in intro.children if n.kind == "heading"] == [2, 2]
    method = next(n for n in intro.children if n.kind == "heading")
    assert method.children[-1].level == 3
    assert_source_tree(text, root)


@pytest.mark.parametrize("marker", ["MADDE 12-", "Madde 3:", "GEÇİCİ MADDE 1 –", "EK MADDE 2-", "MADDE 4/A-"])
def test_madde_bicimleri(marker):
    root = parse(marker + " Hüküm.\n(1) Ayrıntı.")
    assert root.children[0].kind == "article"
    assert root.children[0].children[0].kind == "clause"


def test_numarali_liste_baslikla_karismiyor():
    text = "MADDE 1- Koşullar\n(1) Şartlar:\na) Belgeler:\n1. Kimlik belgesi\n2) Diploma\nb) Süre.\n"
    root = parse(text)
    clause = root.children[0].children[0]
    first, second = clause.children
    assert first.kind == second.kind == "subclause"
    assert [n.kind for n in first.children] == ["list_item", "list_item"]
    assert_source_tree(text, root)


@pytest.mark.parametrize("separator", [" | ", "\t"])
def test_tablo_satirlari_tek_blokta_toplanir(separator):
    text = "1. RAPOR\n" + separator.join(["Ders", "Kredi"]) + "\n" + separator.join(["Türkçe", "3"]) + "\n\nAçıklama."
    root = parse(text)
    table, paragraph = root.children[0].children
    assert table.kind == "table"
    assert paragraph.kind == "paragraph"
    assert "Türkçe" in text[table.start_char:table.content_end_char]
    assert_source_tree(text, root)


def test_markdown_basliklari_ve_tablo_ayiricisi():
    text = "# Üst Başlık\n## Alt Başlık\n| A | B |\n| --- | --- |\n| 1 | 2 |\n"
    root = parse(text)
    assert root.children[0].children[0].level == 2
    assert root.children[0].children[0].children[0].kind == "table"
    assert_source_tree(text, root)


@pytest.mark.parametrize("text", [
    "", " \n\t\n", "  \r\nİlk paragraf.\r\nDevam.\r\n\r\nİkinci paragraf.\r\n  ",
    "İşçi ıİğş\n", "Paragraf.\n\n1.2 Alt başlık\nSon.",
])
def test_bos_duz_turkce_ve_windows_metinlerinde_ofsetler(text):
    root = parse(text)
    assert_source_tree(text, root)
    assert root == parse(text)


def test_basliksiz_metinde_paragraflar_kok_altinda():
    text = "İlk satır.\nDevam satırı.\n\nİkinci paragraf."
    root = parse(text)
    assert [n.kind for n in root.children] == ["paragraph", "paragraph"]
    assert all(not n.children for n in root.children)
    assert_source_tree(text, root)


def test_eksik_ust_duzey_isaretler_kayip_olusturmaz():
    text = "(1) Maddesi olmayan fıkra.\na) Bent.\n\nAçıklama.\n2) Liste.\n(2) Sonraki fıkra."
    root = parse(text)
    assert all(n.kind not in ("clause", "subclause") for n in root.iter_blocks())
    assert_source_tree(text, root)


def test_buyuk_harfli_govde_baslik_sayilmaz():
    text = "BU BİR CÜMLEDİR.\n\n" + "UZUN METİN " * 15
    assert [n.kind for n in parse(text).children] == ["paragraph", "paragraph"]


def test_ragson1_baslik_ve_madde_isaretleri_korunur():
    text = "== Genel Hükümler ==\n\n== MADDE 1 == Amaç.\n(1) Hüküm.\n\n=== Alt Başlık ===\nAçıklama."
    root = parse(text)
    heading = root.children[0]
    assert heading.kind == "heading"
    assert [n.kind for n in heading.children] == ["article", "heading"]
    assert heading.children[0].children[0].kind == "clause"
    assert heading.children[1].level == 2
    assert_source_tree(text, root)


@pytest.mark.parametrize("prefix", [
    "MADDE 1- ", "  MADDE 1 – ", "== MADDE 1 == – ",
    "MADDE 1- (Değişik:RG-9/7/2024-32597) ",
    "== MADDE 1 == – (Değişik:RG-5/12/2015-29553)3 ",
    "MADDE 1- (Ek:RG-1/1/2025-12345) (Değişik ibare:RG-2/2/2025-12346) ",
])
def test_maddeyle_ayni_satirdaki_ilk_fikra(prefix):
    text = prefix + "(1) İlk hüküm.\nDevam satırı.\na) Bent.\n(2) İkinci hüküm."
    root = parse(text)
    article = root.children[0]
    first, second = article.children
    assert first.kind == second.kind == "clause"
    assert first.start_char == len(prefix)
    assert first.children[0].kind == "subclause"
    assert_source_tree(text, root)


def test_madde_govdesindeki_fikra_atfi_yeni_dugum_olmaz():
    root = parse("MADDE 1- Bu hükümde (1) numaralı fıkraya atıf vardır.")
    assert root.children[0].children == []


def test_teknik_basliklarda_karma_harf_ve_ingilizce_aciklama():
    text = "1. Giriş (Introduction)\nAçıklama.\n2. İlgili Çalışmalar (Related Works)\n1. Kimlik belgesi\n"
    root = parse(text)
    assert [n.kind for n in root.children] == ["heading", "heading"]
    assert root.children[1].children[0].kind == "list_item"
    assert_source_tree(text, root)


def test_teknik_raporda_satira_sigmayan_baslik_birlikte_tutulur():
    text = "2. TERMAL GÖRÜNTÜLEME VE DAİRESEL\nHOUGH DÖNÜŞÜMÜ\n(THERMAL IMAGING)\nAçıklama.\n3. SONUÇLAR\nSon."
    root = parse(text)
    first, second = root.children
    assert first.level == second.level == 1
    assert "HOUGH" in text[first.start_char:first.content_end_char]
    assert first.children[0].kind == "paragraph"
    assert_source_tree(text, root)


def test_inceleme_komutu_windows_satir_sonlarini_degistirmez(tmp_path):
    text = "BİRİNCİ BÖLÜM\r\nMADDE 1- (1) Türkçe hüküm.\r\n"
    path = tmp_path / "örnek.txt"
    path.write_bytes(text.encode("utf-8"))
    script = Path(__file__).resolve().parents[1] / "scripts" / "inspect_structure.py"
    result = subprocess.run([sys.executable, str(script), str(path)], capture_output=True, check=True)
    tree = json.loads(result.stdout.decode("utf-8"))
    assert tree["end_char"] == len(text)
    assert tree["children"][0]["children"][0]["children"][0]["start_char"] == text.index("(1)")


def test_pdf_denklemi_sekme_icerse_de_tablo_sayilmaz():
    text = "3. YÖNTEM\nHassasiyet = doğru\tpozitif / toplam\n(doğru\tpozitif + yanlış\tpozitif)\n"
    root = parse(text)
    assert not any(n.kind == "table" for n in root.iter_blocks())
    assert_source_tree(text, root)


def test_matematik_normu_pipe_ayiricili_tablo_sayilmaz():
    text = "Vektör normu ||w|| değeri ile hesaplanır.\n"
    assert parse(text).children[0].kind == "paragraph"


def test_orcid_ve_sayisal_parametreler_baslik_sayilmaz():
    text = "(ORCID: 0000-0002-1234-5678)\n\nC:104 C:103 C:102 C:101\n"
    assert all(n.kind == "paragraph" for n in parse(text).iter_blocks())


def test_teknik_metnin_numarali_secimleri_yasal_fikra_degildir():
    text = "3. BULGULAR\n(1) Katılmıyorum\n(2) Katılıyorum\na) Diğer seçenek\n"
    root = parse(text)
    assert [n.kind for n in root.children[0].children] == ["list_item"] * 3
    assert_source_tree(text, root)


def test_teknik_metin_yontem_ve_sonuc_basliklari():
    text = "Öz\nÖzet metni.\n2. Materyal ve Metot\nYöntem metni.\n4. Tartışma ve Sonuç\nSonuç metni."
    root = parse(text)
    assert len(root.children) == 3
    assert all(n.kind == "heading" for n in root.children)
    assert_source_tree(text, root)


def test_resmi_raporda_bosluksuz_numarali_basliklar():
    text = "1. GİRİŞ\nGiriş metni.\n1.1.Amaç\nAmaç metni.\n1.2.Önem\nÖnem metni.\n1.2.1.Kapsam\nAlt metin."
    root = parse(text)
    heading = root.children[0]
    children = [n for n in heading.children if n.kind == "heading"]
    assert [n.level for n in children] == [2, 2]
    assert children[1].children[-1].level == 3
    assert_source_tree(text, root)


def test_kompakt_baslik_kurali_doi_ile_karismaz():
    text = "10.17341/gazimmfd.507225\n\nAçıklama."
    assert parse(text).children[0].kind == "paragraph"


def test_dogrulanmis_pdf_ustbilgisi_alt_basligi_bolmez():
    text = (
        "TEKNİK RAPOR\n\n1. GİRİŞ\n\n1.1 Yöntem\nİlk sayfa.\n\n"
        "TEKNİK RAPOR\n\n1.1.1 Alt yöntem\nİkinci sayfa."
    )
    root = parse_structure(Document("rapor", text), repeated_headers=("TEKNİK RAPOR",))
    intro = root.children[1]
    method = intro.children[0]
    assert method.children[-1].kind == "heading"
    assert method.children[-1].level == 3
    headers = [n for n in root.iter_blocks() if n.label == "TEKNİK RAPOR"]
    assert [n.kind for n in headers] == ["heading", "paragraph"]
    assert_source_tree(text, root)


@pytest.mark.parametrize("value", ["0.836", "2.5", "1.234", "04.05.2015", "4.5.2015", "04.05.2015 TARİHİ", "0.836 AÇIKLAMA"])
def test_ondalik_tarih_ve_kodlar_baglam_olmadan_baslik_degil(value):
    text = f"Ölçülen değer:\n\n{value}\n\nAçıklama."
    root = parse(text)
    assert not any(n.kind == "heading" for n in root.iter_blocks())
    assert_source_tree(text, root)


@pytest.mark.parametrize("value", ["TYT", "SAY", "SÖZ", "DİL", "GÜNÜ", "ÖSYM"])
def test_kisa_buyuk_harfli_hucre_tek_basina_baslik_degil(value):
    assert parse(value).children[0].kind == "paragraph"
    assert parse(f"# {value}").children[0].kind == "heading"


@pytest.mark.parametrize("value", ["2 YIL", "1 SERVİS", "30 SERVIS", "7 yıl", "20 İŞ GÜNÜ", "3 ADET", "2,5 SAAT"])
def test_sayi_ve_birim_iceren_hucre_baslik_degil(value):
    text = f"1. GİRİŞ\nAçıklama.\n\n{value}\n\n2. SONUÇ\nSon metin."
    root = parse(text)
    assert [n.label for n in root.children] == ["1. GİRİŞ", "2. SONUÇ"]
    assert_source_tree(text, root)


def test_birim_kurali_acik_basliklari_ve_kanun_adlarini_korur():
    text = "# 2 YIL\nAçıklama.\n\n1. SERVİS\nAçıklama.\n\n6502 SAYILI TÜKETİCİNİN KORUNMASI HAKKINDA KANUN\n"
    root = parse(text)
    assert [n.kind for n in root.children] == ["heading", "heading", "heading"]
    assert_source_tree(text, root)


def test_birimli_hucreler_pdf_tablosunda_sayisal_kanit_sayilir():
    text = "Tablo 1. Garanti ve servis\nÜrün\nGaranti\nServis\nCihaz A\n2 YIL\n1 SERVİS\n\nSONUÇ\nSon metin."
    root = parse(text)
    assert [n.kind for n in root.children] == ["table", "heading"]
    assert_source_tree(text, root)


def test_mevzuat_eki_urun_sutunlari_tablo_baglamini_korur():
    text = (
        "EK-1\nÜrün listesi\n\nSEKTÖR/ÜRÜN\nGARANTİ SÜRESİ\n"
        "1.1.1\nTANSİYON ALETLERİ\n2 YIL\n\n1.1.2 KAN DEĞERİ ÖLÇEN CİHAZLAR\n2 YIL\n\n"
        "GARANTİ BELGESİ YÖNETMELİĞİ\nMADDE 1- (1) Hüküm."
    )
    root = parse(text)
    tables = [n for n in root.iter_blocks() if n.kind == "table"]
    assert len(tables) == 1
    assert text[tables[0].start_char:tables[0].content_end_char].startswith("SEKTÖR/ÜRÜN")
    assert tables[0].content_end_char == text.index("GARANTİ BELGESİ YÖNETMELİĞİ")
    assert any(n.kind == "article" for n in root.iter_blocks())
    assert_source_tree(text, root)


@pytest.mark.parametrize("text", [
    "Ürün\nGaranti Süresi\nAçıklama\nHenüz ölçüm yok\n\n1. GİRİŞ\nMetin.",
    "Garanti süresi ve servis sayısı incelendi.\nÜrün\nCihaz A\n2 YIL\nCihaz B\n5 YIL\n",
])
def test_urun_sutunu_tek_basina_ve_govdedeki_atif_tablo_olmaz(text):
    root = parse(text)
    assert not any(n.kind == "table" for n in root.iter_blocks())
    assert_source_tree(text, root)


def test_ek_tablo_yeni_yonetmelikte_biter_ayni_altbilgide_bitmez():
    text = (
        "Garanti Belgesi Yönetmeliği\nEK-1\nSEKTÖR/ÜRÜN\nGARANTİ SÜRESİ\n"
        "Cihaz A\n2 YIL\nGaranti Belgesi Yönetmeliği\nCihaz B\n5 YIL\n\n"
        "Satış Sonrası Hizmetler Yönetmeliği\n13 Haziran 2014 Resmî Gazete\nMADDE 1- (1) Hüküm."
    )
    root = parse(text)
    table = next(n for n in root.iter_blocks() if n.kind == "table")
    assert "Cihaz B" in text[table.start_char:table.content_end_char]
    assert table.content_end_char == text.index("Satış Sonrası")
    assert_source_tree(text, root)


def test_metinsiz_alt_baslik_icin_numarali_ust_baslik_gerekir():
    assert parse("1.1.1\nAçıklama.").children[0].kind == "paragraph"
    text = "1. GİRİŞ\n1.1 Yöntem\n1.1.1\nAlt bölüm.\n2.5\nÖlçüm."
    root = parse(text)
    headings = [n for n in root.iter_blocks() if n.kind == "heading"]
    assert [n.label for n in headings] == ["1. GİRİŞ", "1.1 Yöntem", "1.1.1"]
    assert_source_tree(text, root)


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_duzlesmis_pdf_tablosunda_hucreler_baslik_olmaz(newline):
    text = newline.join([
        "1. GİRİŞ", "Açıklama.", "", "Tablo 1C Testlerin ağırlıkları", "",
        "Puan Türü", "", "Türkçe", "Matematik", "TYT", "33", "17", "SAY", "0.836", "04.05.2015", "",
        "2. SONUÇ", "Sonuç metni.",
    ])
    root = parse(text)
    assert [n.label for n in root.children] == ["1. GİRİŞ", "2. SONUÇ"]
    table = next(n for n in root.iter_blocks() if n.kind == "table")
    assert text[table.start_char:table.content_end_char].startswith("Tablo 1C")
    assert "04.05.2015" in text[table.start_char:table.content_end_char]
    assert table.content_end_char == text.index("2. SONUÇ")
    assert_source_tree(text, root)


def test_tablo_atfi_ve_tek_baslik_tablo_sayilmaz():
    text = (
        "Tablo 1’de bulgular verilmiştir.\nAçıklama.\n\n"
        "Tablo 2. Henüz veri yok\nAçıklama.\n\n"
        "Tablo 3. Tek ölçüm\nModel\nBaşarı\n85\n\n2. SONUÇ\nSonuç metni."
    )
    root = parse(text)
    assert not any(n.kind == "table" for n in root.iter_blocks())
    assert_source_tree(text, root)


def test_pdf_tablosu_govdeyi_yutmaz_ve_ikinci_tabloyu_birlestirmez():
    text = (
        "Tablo 1. Deneyler\nModel\nDeğer\nA\n0.836\nB\n0.912\n\n"
        "Bu deneylerin sonuçları aşağıda açıklanmıştır.\n\n"
        "Tablo 2. Yeni deneyler\nModel\nDeğer\nC\n0.731\nD\n0.824\n\nSONUÇ\nSon metin."
    )
    root = parse(text)
    tables = [n for n in root.iter_blocks() if n.kind == "table"]
    assert len(tables) == 2
    assert "Bu deneylerin" not in text[tables[0].start_char:tables[0].content_end_char]
    assert root.children[-1].label == "SONUÇ"
    assert_source_tree(text, root)


def test_bitisik_pdf_tablo_basliklari_ayri_bloklar_baslatir():
    text = "Tablo 1. Ölçüm\nTür\nDeğer\nA\n1\nB\n2\nTablo 2. Ölçüm\nTür\nDeğer\nC\n3\nD\n4\n"
    root = parse(text)
    assert [n.kind for n in root.children] == ["table", "table"]
    assert_source_tree(text, root)


def test_tekrarlanan_pdf_filigrani_baslik_degil():
    text = ("ÖSYM" * 12 + "\n") * 50 + "\n1. GİRİŞ\nAçıklama."
    root = parse(text)
    assert [n.kind for n in root.children] == ["paragraph", "heading"]
    assert_source_tree(text, root)


def test_osym_gercek_hucreleri_ve_tum_korpusta_kaynak_korunur():
    from trchunk.data.dataset import load_documents

    documents = load_documents(Path(__file__).resolve().parents[1] / "data" / "documents.jsonl")
    for doc in documents:
        root = parse_structure(doc)
        assert_source_tree(doc.text, root)
        if doc.doc_id == "OSYM-YKS":
            headings = [n.label for n in root.iter_blocks() if n.kind == "heading"]
            assert not set(headings) & {"TYT", "SAY", "SÖZ", "GÜNÜ"}
            assert any(n.kind == "table" for n in root.iter_blocks())
            assert any(h.startswith("3.10.1.") for h in headings)
        if doc.doc_id == "TKHK-6502":
            headings = [n.label for n in root.iter_blocks() if n.kind == "heading"]
            assert not set(headings) & {"2 YIL", "1 SERVİS", "10 YIL", "30 SERVİS"}
            assert any(h.startswith("6502 SAYILI") for h in headings)
            assert any(n.kind == "table" for n in root.iter_blocks())
