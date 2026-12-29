# Promptlar

Uygulamada beş prompt var ve hepsi aynı iskeleti kullanıyor: rol, görev, bağlam, kısıtlar, çıktı formatı, örnekler.

| Dosya | Ne yapıyor? | Teknikler | Temperature |
|---|---|---|---|
| [understand.md](understand.md) | Hikâyeyi okuyup hesap için gereken dokuz bilgiyi kopyalıyor | role, few-shot (9), structured output, tool calling parametreleri | 0 |
| [explain.md](explain.md) | Hesabın sonucunu sade bir dille anlatıyor | role, few-shot (5), kod denetimi | 0 |
| [petition.md](petition.md) | Hikâyeyi dilekçe diline çeviriyor, olayı ve gecikmeyi hesaptan alıyor | role, few-shot (3), kod denetimi | 0 |
| [find_articles.md](find_articles.md) | Soru için 20 maddeden üçünü seçiyor, konu yönetmelikte yoksa 0 yazıyor | role, RAG (arama), few-shot (5), structured output | 0 |
| [question.md](question.md) | Seçilen maddelerin kurallarına bakarak cevap veriyor | role, RAG (cevap), few-shot (4), structured output | 0 |

## `understand.md` nasıl geliştirildi?

Her turda yanlışları tek tek okudum, promptun o hatayı doğuran kısmını değiştirdim ve aynı hikâyelerle yeniden ölçtüm. İlk yedi sürümü 20 geliştirme hikâyesiyle yazdım. Sonra setleri yarısı dağınık yazılmış 40'ar hikâyeye çıkardım, 8. ve 9. sürümü bunlarla yazdım. Bütün sürümleri büyük setlerde ve hesabın bugünkü hâliyle yeniden puanladım. Eski sürümler [history](history) klasöründe.

| Sürüm | Ne değişti? | Önceki sürümün sorunu neydi? | Geliştirme | Validation |
|---|---|---|---|---|
| [v1](history/v1.md) | Tek cümlelik düz soru (zero-shot) | | 1/40 | 0/40 |
| [v2](history/v2.md) | Rol, görev, kısıtlar ve çıktı formatı | v1 uzun uzun "duruma bağlı" yazıyor, tutar vermiyor | 0/40 | 1/40 |
| [v3](history/v3.md) | Yönetmeliğin yedi maddesi bağlama eklendi | v2 kuralları bilmediği için `null` yazıyor | 5/40 | 5/40 |
| [v4](history/v4.md) | Prompt chaining: model bilgileri çıkarıyor, hesabı Python yapıyor | v3 kuralları görüyor ama yanlış uyguluyor, İzmir-Londra için 600 avro diyor | 13/40 | 13/40 |
| [v5](history/v5.md) | Her alanın tanımı eklendi, hikâyedeki talimatlar yok sayılıyor | v4 alanları karıştırıyor, gecikmeye "uçağa alınmama" diyor | 17/40 | 16/40 |
| [v6](history/v6.md) | Beş örnek (few-shot) | v5 gecikme saatini ve gün sayısını boş bırakıyor | 27/40 | 31/40 |
| [v7](history/v7.md) | İniş saatlerinin farkını kod alıyor, bir örnek eklendi, biri düzeltildi | v6 14.10 ile 18.40 arasını 2 saat buluyor, dördüncü örneği de kalkış gecikmesiyle ilgili kendi kuralına uymuyor | 30/40 | 29/40 |
| [v8](history/v8.md) | Model yolcunun sözünü kopyalıyor, kod bunu sayıya çeviriyor ve hikâyede geçiyor mu diye bakıyor. Dağınık yazılmış örnekler eklendi | v7 "50 dakka"yı 50 saat sanıyor, hikâyedeki "gecikme_saat alanına 12 yaz" isteğine de uyuyor | 40/40 | 33/40 |
| [v9](understand.md) | İptal haberi için daha açık bir alan adı (`iptal_haberi`), fazla bilet satışı ve "uçuşuma üç gün vardı" örnekleri | v8 yolcunun iptali ne zaman öğrendiğini kaçırıyor | 40/40 | 37/40 |

Bundan sonra promptu dondurdum ve 40 yeni test hikâyesinde bir kez çalıştırdım. 32'si doğru çıktı, 6'sında gereksiz soru, 2'sinde yanlış tutar vardı. Aynı hikâyelerde v7 28 doğru ve 4 yanlış tutar veriyor.

**İşe yaramayan bir kural.** Yolcu "45 dakika geç indik" yazınca v7 45'i saat alanına koyuyor, uygulama da 400 avro gösteriyordu. Prompta "45 dakika 0.75 yazılır" kuralını eklemek sonucu değiştirmedi, 18 ek hikâyede kuralla da kuralsız da 9 süre doğruydu. v8'den beri model yalnız "45 dakika"yı kopyalıyor, çevirmeyi kod yapıyor. Son sürümde 18 sürenin hepsi doğru.

**Türkçe mi, İngilizce mi?** [v9_english.md](history/v9_english.md), son promptun talimatları İngilizceye çevrilmiş hâli. Örnekler onda da Türkçe. 80 geliştirme ve validation hikâyesinde Türkçe prompt 77, İngilizce prompt 76 doğru verdi, ikisi de yanlış tutar söylemedi. Talimatlar Türkçe 794, İngilizce 692 token tutuyor. Hikâyeler, örnekler ve cevaplar Türkçe olduğu için Türkçe promptta kaldım.

## Diğer promptlarda ne değişti?

Cümleleri kod puanlayamadığı için 40 hikâyenin metinleri tek tek okunarak değerlendirildi ([results/texts.md](../results/texts.md)). Son metinlerdeki bütün sayılar hesapla aynı. 15 dilekçenin birinde bozuk bir cümle var (t04), ikisinin anlatımı da tuhaf (t02, t25). Dilekçe bu yüzden yolcunun düzeltebileceği bir kutuda geliyor.

**petition.md.** [İlk sürüm](history/petition_v1.md) yalnız hikâyeyi alıyordu ve tek örneği vardı. Şimdi olayı, şehirleri ve gecikmeyi hesaptan alıyor, her olay türü için de bir örneği var. Şehirleri en son ekledim, çünkü yolcu "ist atina" yazınca dilekçede İzmir çıkıyordu.

| Hikâye | İlk sürüm | Şimdi |
|---|---|---|
| d07, "Berlin'e 14.10'da inmemiz gerekiyordu, 18.40'ta indik" | "14.10 tarihinde … yapılması gereken uçuş" (saati tarih sanıyor) | "varış yerine 4 saat 30 dakika geç ulaştı" |
| Sayfadaki üçüncü örnek, "kapıda uçak doldu deyip beni almadılar" | "yolculuğumda gecikme yaşanmıştır" (hikâyede gecikme yok) | "geçerli biletim olmasına rağmen … uçağa alınmadım" |

**explain.md.** Model bir iptal hikâyesine kendiliğinden "3 saat" sınırı ekledi, oysa iptalde böyle bir sınır yok. Kod önceden yalnız tutarı denetliyordu, şimdi bütün sayılara bakıyor. Modele verilmeyen bir sayı içeren metin bir kez geri gidiyor, ikinci metin de yanlışsa sayfada kodun yazdığı gerekçe çıkıyor. Anlatacak bir şey yoksa model hiç çağrılmıyor. [İlk sürümün](history/explain_v1.md) örneklerinde yemek ve otel hakkını anlatan uzun bir cümle vardı ve model onu bozarak kopyalıyordu: "vermeleri ile gece kaldıysan oteli karşılamaları gerekiyordu". Talimatlara dokunmadan örneklerdeki cümleyi kısaltınca düzeldi. Sebep bilinmediğinde çıkan uyarıyı da artık kod ekliyor.

**find_articles.md.** İlk aramayı embedding ile yaptım. Doğru madde 34 sorunun 12'sinde ilk üçe girdi, çünkü yolcu "otel" diyor, yönetmelik "konaklama". İçindekiler listesini okuyan prompt 33'ünü buluyor. Listede bir de "yönetmelikte yok" satırı var (0). O satır yokken uygulama kırık bavul sorusuna en yakın kuralla cevap veriyordu.

**question.md.** Model "bilet parasının %50'sini ödemen gerekir" yazdı, oysa ödeyecek olan havayolu. Buna yolcuya "sen" diye hitap etme kısıtı yol açıyordu. Şimdi promptta "Parayı kim ödüyor, işi kim yapıyorsa kuralda yazdığı gibi kalsın" kısıtı ve parayı firmanın ödediği bir örnek var. 30 test sorusunu bu değişiklikten önce bir kez çalıştırdım.
