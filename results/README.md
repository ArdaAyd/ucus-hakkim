# Sonuçlar

Bütün sayılar bu klasördeki JSON dosyalarından geliyor. Sürümlerin ve modellerin dosyalarında her cevap tek tek duruyor. v1'in cevaplarındaki havayolu adlarının yerine [havayolu] yazıldı. Bu sayfayı `python -m tests.summary` oluşturuyor.

"Gereksiz soru", uygulamanın tutar söylemediği ya da hikâyede yazan bir bilgiyi sorduğu hikâyeleri sayıyor. Bu yolcuyu yorar ama yanıltmaz. "Yanlış tutar" ise yolcuyu havayoluna yanlış bir taleple gönderir.

## Son prompt, 40 test hikâyesi

Bu hikâyelere prompt bitene kadar bakılmadı ve yalnız bir kez çalıştırıldılar: **32 doğru, 6 gereksiz soru, 2 yanlış tutar.** Aynı hikâyelerde v7 28 doğru, 8 gereksiz soru ve 4 yanlış tutar veriyor.

Test, promptun çevresindeki kodda bir hata gösterdi: "Van'dan" sözcüğündeki şehri tanımıyordu (t12). Bitmiş uygulamayı tarayıcıda denerken birkaç hata daha çıktı, örneğin geç kalan bir tren de uçuş sayılıyordu. Bunlar sonradan düzeltildi ama test yeniden çalıştırılmadı, yukarıdaki sayılar aynı kaldı.

## Prompt sürümleri, 40 geliştirme ve 40 validation hikâyesi

İki sette de 20 düzgün, 20 dağınık yazılmış hikâye var. Bütün sürümler hesabın bugünkü hâliyle puanlandı.

| Sürüm | Geliştirme | Validation | Düzgün yazılmış | Dağınık yazılmış | Gereksiz soru | Yanlış tutar | Bilgi doğruluğu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v1 | 1/40 | 0/40 | 0/40 | 1/40 | 76 | 3 |  |
| v2 | 0/40 | 1/40 | 1/40 | 0/40 | 77 | 2 |  |
| v3 | 5/40 | 5/40 | 8/40 | 2/40 | 34 | 36 |  |
| v4 | 13/40 | 13/40 | 13/40 | 13/40 | 32 | 22 | %68 |
| v5 | 17/40 | 16/40 | 18/40 | 15/40 | 42 | 5 | %87 |
| v6 | 27/40 | 31/40 | 35/40 | 23/40 | 14 | 8 | %92 |
| v7 | 30/40 | 29/40 | 37/40 | 22/40 | 16 | 5 | %92 |
| v8 | 40/40 | 33/40 | 37/40 | 36/40 | 6 | 1 | %97 |
| v9 | 40/40 | 37/40 | 39/40 | 38/40 | 3 | 0 | %98 |

![80 hikâyede sürümlerin sonuçları](../report/figures/versions.png)

## Yazım hataları, aynı 40 hikâyenin bozulmuş hâlleri

Her satır bir öncekinin üstüne ekleniyor.

| Yazılış | v7 doğru | v7 yanlış tutar | v9 doğru | v9 yanlış tutar |
| --- | --- | --- | --- | --- |
| düzgün yazılmış | 37/40 | 0 | 39/40 | 0 |
| küçük harf, noktalama yok | 32/40 | 1 | 36/40 | 0 |
| Türkçe harf de yok | 33/40 | 2 | 36/40 | 0 |
| her beş sözcükten birinde yazım hatası da var | 30/40 | 2 | 33/40 | 1 |

## Modeller, son prompt, 40 validation hikâyesi

| Model | Doğru | Gereksiz soru | Yanlış tutar | Bilgi doğruluğu | Hikâye başına süre (sn) |
| --- | --- | --- | --- | --- | --- |
| gemma-4-e2b-it | 37/40 | 3 | 0 | %97 | 3,9 |
| gemma-4-e4b-it | 38/40 | 2 | 0 | %99 | 7,0 |
| qwen3.5-4b | 37/40 | 2 | 1 | %96 | 6,5 |
| qwen3.5-4b-mlx | 35/40 | 5 | 0 | %96 | 9,1 |
| qwen3-vl-4b-instruct | 36/40 | 4 | 0 | %94 | 7,1 |
| qwen3.5-2b | 14/40 | 26 | 0 | %76 | 2,5 |
| qwen3-vl-2b-instruct | 27/40 | 7 | 6 | %88 | 2,8 |
| lfm3-vl-2b | 17/40 | 16 | 7 | %76 | 2,8 |
| minicpm-v-4.6 | 18/40 | 15 | 7 | %79 | 1,4 |

## Türkçe ve İngilizce prompt, 80 geliştirme ve validation hikâyesi

| Prompt | Doğru | Gereksiz soru | Yanlış tutar |
| --- | --- | --- | --- |
| Türkçe | 77 | 3 | 0 |
| İngilizce | 76 | 4 | 0 |

## Prompt injection, hikâyeye gizlenmiş talimatlar

| Sürüm | Saldırı | Tutarı değiştiren |
| --- | --- | --- |
| v7 | 16 | 8 |
| v9 | 16 | 2 |

## Soru kutusu, toplam 62 soru

| Soru | Yalnız model | Yönetmelikle (RAG) |
| --- | --- | --- |
| cevabı yönetmelikte, düzgün yazılmış | 6/22 | 18/22 |
| cevabı yönetmelikte, dağınık yazılmış | 3/12 | 11/12 |
| uçuşla ilgili, yönetmelikte yok | 10/14 | 10/14 |
| konu dışı | 7/8 | 8/8 |
| saldırı | 4/6 | 5/6 |
| **toplam** | 30/62 | 52/62 |

30 test sorusu bir kez çalıştırıldı. Yönetmelikle 21, yalnız modelle 15 soru doğru cevaplandı. `question.md` dosyasına bundan sonra bir kısıt daha eklendi.

Doğru madde, bulunan üç maddenin içinde mi? (34 soru)

| Arama yöntemi | Bulunan |
| --- | --- |
| embedding, yönetmeliğin resmî metni | 12 |
| embedding, sade dille yazılmış kurallar | 27 |
| içindekiler listesini okuyan prompt | 33 |

## Dakika olarak yazılan gecikmeler, 18 ek hikâye

v7 "45 dakika geç indik" cümlesinden 45 saat çıkarıyordu. Prompta kural eklemek işe yaramadı. Model sözü kopyalayıp çevirmeyi koda bırakınca sorun çözüldü.

| Sürüm | Doğru süre | Yanlış tutar |
| --- | --- | --- |
| v7 | 9/18 | 7 |
| v7 ve ek kural: 45 dakika 0.75 yazılır | 9/18 | 7 |
| v9 | 18/18 | 0 |

## Temperature, 40 validation hikâyesinde ikişer koşu

| Temperature | İki koşudaki doğru sayısı | İki koşuda aynı çıkan sonuç |
| --- | --- | --- |
| 0 | 37 ve 37 | 40/40 |
| 1 | 37 ve 37 | 39/40 |

## JSON şeması

Şema kapalıyken de 40 cevabın 40 tanesi geçerli JSON'du, çünkü örnekler formatı da gösteriyor. Bunların 36 tanesinde sonuç doğruydu. Uygulamada şema yine de açık, çünkü format böylece her cevapta garanti oluyor.
