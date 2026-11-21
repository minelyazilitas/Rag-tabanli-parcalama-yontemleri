# #75 — C5 yapısal parçalayıcı kabul kaydı

Tarih: 21 Kasım 2026. Ön koşul #74, PR #110 ile main’e alındıktan sonra C5 kendi branch’inde geliştirildi. ragson1 projesindeki paketleme, boyut aşımı ve overlap mantığı referans alındı; #74 yapı ağacına ve mevcut BaseChunker/Chunk arayüzüne uyarlandı.

## Tamamlanan davranışlar

- Kaynak ağacının yalnız yaprakları değil, başlık/madde düğümlerinin kendi metin blokları da sırayla tüketilir. Böylece başlık veya madde metni kaybolmaz.
- Boyuta sığan madde tek bir atomik birim olarak paketlenir. Aynı başlık altında bütçe izin verdiği kadar madde birleştirilir; fıkraları ayırmak veya overlap eklemek için uygun madde bölünmez.
- Uzun madde alt birimleri üzerinden; hâlâ büyük kalan blok paragraf → cümle → kelime → zorunlu karakter sınırıyla bölünür. Kelime/cümle bölünemeyecek kadar uzunsa kaynak karakterleri korunarak ilerlenir; sonsuz döngü veya sessiz kırpma yoktur.
- Başlık yolu ve kaynak konumları metadata’da her zaman vardır. Başlığın embedding metnine eklenmesi ayrı ayardır; chunk.text değiştirilmez. Gövde ve nihai embedding girdisi bütçesi ayrı ayrı denetlenir.
- Overlap aynı başlık içindeki tam birimlerden alınır. Yeni maddeyle beraber sığmayan suffix azaltılır/atlanır; başlık sınırı geçilmez.
- C5 adıyla registry’ye eklendi. Model yüklemeden, dışarıdan sağlanan ortak count_tokens fonksiyonuyla çalışır. #53 sayacı ve #62 cümle bölücüsü bu işin içinde yeniden yazılmadı; entegrasyon için parametreleri vardır.

## Otomatik testler

- `PYTHONPATH=src .venv/bin/python -m pytest -q`: 77 test geçti (C5 için 26 yeni test koşulu).
- `.venv/bin/ruff check .` ve `git diff --check`: başarılı.
- Sığan madde bütünlüğü, uzun madde/fıkra bölme, başlık metadata’sı, embedding seçeneği, ham/embedding token bütçeleri, overlap’ın ilerlemesi ve başlık sınırı, Unicode/CRLF konumları, boş/başlıksız belge, tek uzun kelime, sayaç ve bölücü hataları, tekrarlanabilirlik test edildi.

## Gerçek tokenizer ve veri

- Tokenizer: BAAI/bge-m3; yerel snapshot revizyonu `5617a9f61b028005a4858fdac845db406aefb181`.
- Transformers: 5.21.0. Sayaç `add_special_tokens=False`, `truncation=False` ile tokenizer input_ids uzunluğudur. Model ağırlıkları, embedding ve LLM kullanılmadı.
- tokenizer.json SHA-256: `21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08`.
- Kaynaklar #74’teki [11 belgeli manifest](../tests/fixtures/structure_review/manifest.json) ile aynıdır: 3 yönetmelik, 2 gerçek teknik rapor ve ek 6 araştırma makalesi. Kaynak hash’leri tekrar doğrulandı.
- Her ayar 11 belgede, başlık ekleme kapalı ve açık çalıştırıldı. Üç ayar × iki mod × 11 belge = 66 koşul. Bu bir retrieval/yanıt kalitesi deneyi değildir; sadece C5 kaynak/token/yapı sözleşmesi kontrolüdür.

| Chunk boyutu | İstenen overlap | Koşul | En büyük embedding token sayısı | Uygun madde kontrolü* | Sonuç |
|---:|---:|---:|---:|---:|---|
| 1024 | %0 | 22 | 1024 | 290 | Geçti |
| 256 | %20 | 22 | 256 | 183 | Geçti |
| 512 | %10 | 22 | 512 | 236 | Geçti |

*Aynı madde farklı ayar ve başlık modlarında yeniden sınanır; bu sütun benzersiz madde sayısı değildir. Uygunluk hem kaynak hem başlık eklenmiş embedding metninin bütçesine göre belirlenir. Başlık eklemek kullanılabilir gövde bütçesini azaltabilir.

## 512 token / %10 overlap — belge bazında sonuç

| Belge | Başlıksız embedding: chunk | Başlıklı embedding: chunk | Uygun madde: kapalı/açık | Sonuç |
|---|---:|---:|---:|---|
| MTSK | 89 | 87 | 47/45 | Geçti |
| DOGUS-LIS | 29 | 30 | 41/41 | Geçti |
| YOK-LISANSUSTU | 33 | 34 | 31/31 | Geçti |
| GAZIMMFD-MAYIN | 27 | 27 | 0/0 | Geçti |
| GMBD-DRONE | 28 | 29 | 0/0 | Geçti |
| IJMSIT-IOT | 17 | 17 | 0/0 | Geçti |
| DEUMFD-DVM | 15 | 16 | 0/0 | Geçti |
| ITBAD-YSABEYIN | 24 | 24 | 0/0 | Geçti |
| SDUSBED-YZSAGLIK | 24 | 24 | 0/0 | Geçti |
| TUCBS-BLOKZINCIR | 186 | 190 | 0/0 | Geçti |
| BKM-MAHREMIYET | 209 | 216 | 0/0 | Geçti |

Her koşulda bütün chunk.text değerleri özgün karakter dilimine eşitti. Chunk’lar boşluklar dahil belgenin tamamını kapsadı ve artan bitiş konumlarıyla ilerledi. Kaynak ve embedding token sayıları gerçek tokenizer ile yeniden hesaplandı. Uygun her madde en az bir chunk’ta tam bulundu; hiçbir chunk başlangıcı veya bitişi bu maddenin içine düşmedi.

## #75 kabul matrisi

| Issue koşulu | Kanıt | Sonuç |
|---|---|---|
| Yapı ağacını hedef boyuta kadar paketleme; sığan maddenin fıkralarını ayırmama | Sentetik yönetmelik testleri + üç gerçek yönetmelikte tüm uygun madde sınırları | Tamamlandı |
| Büyük bölümü kendi içinde paragraf/cümle sınırından bölme | Uzun madde/fıkra ve düz metin testleri; iki raporda üç boyut ayarı | Tamamlandı |
| Başlık metadata’sı ve embedding’e ekleme ayarı | heading_path/heading_spans + get_embedding_text; iki modun ayrı token doğrulaması | Tamamlandı |
| Zayıf yapılı metinde C2 benzeri davranış | Paragraf/cümle/kelime fallback’i ve başlıksız uzun metin testleri | Tamamlandı |
| C5 adıyla oluşturma | get_chunker("C5", count_tokens=ortak_sayac) ve registry testi | Tamamlandı |
| Yönetmelikte boyut izin verdiği sürece madde bölünmemesi | 66 gerçek belge/ayar kontrolü + %0/%10/%80 overlap sentetik sınır testleri | Tamamlandı |

## Tekrar çalıştırma ve entegrasyon

Kaynak .txt dosyaları data/raw/structure-review altında ve tokenizer yerel önbellekte olmalıdır. İndirilen model/soru verisi veya sonuç klasörü Git’e eklenmez.

```sh
python scripts/check_c5_review.py tests/fixtures/structure_review/manifest.json data/raw/structure-review --tokenizer BAAI/bge-m3 --chunk-size 512 --overlap 0.1 --output results/c5_review/512_overlap10.json
```

Diğer iki kontrol için chunk-size/overlap sırasıyla 256/0.2 ve 1024/0 kullanılır. Her çağrı iki başlık modunu çalıştırır. Tokenizer sürümü veya ortak sayaç tanımı değişirse token sonuçları yeniden doğrulanmalıdır.

Selim’in ortak sayacı hazır olduğunda C5 constructor’ına aynı fonksiyon verilir. Embedding tarafı başlık seçeneği için chunk.text yerine get_embedding_text(chunk) okur; varsayılan modda bu fonksiyon kaynak metni aynen döndürür. Cümle bölücüsü isteğe bağlıdır; verilmediğinde fallback Türkçe kısaltmaları özel olarak çözmeyen sezgisel sınırlardır.

#76 birleşik C4/C5 testlerinin ve #78 C6 özelliklerinin görev sahipliği değiştirilmedi. Bu PR yalnız #75’i teslim eder.
