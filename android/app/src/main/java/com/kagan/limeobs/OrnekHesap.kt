package com.kagan.limeobs

import java.time.LocalDate
import java.time.format.DateTimeFormatter

/**
 * Örnek hesap: okul hesabı olmadan uygulamayı denemek için uydurma veriler (masaüstündeki limeobs_qt/demo.py'nin eşi).
 * Açıkken ağa çıkılmaz; kayıtlı giriş, widget özeti ve ders hatırlatıcısı değişmez. Çıkış yapınca kapanır.
 *
 * Mağaza incelemesi için test bilgileri (yalnızca uygulamanın içinde tanınır, gerçek bir hesap değildir):
 *   okul adresi: demo.limeobs   T.C.: 11111111111   şifre: demo1234
 */
object OrnekHesap {
    private const val OKUL = "demo.limeobs"
    private const val TC = "11111111111"
    private const val SIFRE = "demo1234"

    val TEST_BILGILERI = Triple(OKUL, TC, SIFRE)

    fun bilgilerMi(adres: String, tc: String, sifre: String): Boolean {
        val a = adres.trim().lowercase().removePrefix("https://").removePrefix("http://").trimEnd('/')
        return a == OKUL && tc.trim() == TC && sifre.trim() == SIFRE
    }

    private val saatler = listOf("08:30 - 09:10", "09:20 - 10:00", "10:10 - 10:50", "11:00 - 11:40", "11:50 - 12:30",
        "13:20 - 14:00", "14:10 - 14:50")
    private val hafta = mapOf(
        1 to listOf("ZEYNEP ARSLAN" to "TÜRKÇE", "ZEYNEP ARSLAN" to "TÜRKÇE", "MURAT KOÇ" to "MATEMATİK", "MURAT KOÇ" to "MATEMATİK",
            "ELİF ŞAHİN" to "FEN BİLİMLERİ", "CAN AYDIN" to "İNGİLİZCE", "SELİN ÖZ" to "BEDEN EĞİTİMİ"),
        2 to listOf("MURAT KOÇ" to "MATEMATİK", "ELİF ŞAHİN" to "FEN BİLİMLERİ", "ELİF ŞAHİN" to "FEN BİLİMLERİ",
            "AHMET YILDIZ" to "T.C. İNKILAP TARİHİ", "ZEYNEP ARSLAN" to "TÜRKÇE", "CAN AYDIN" to "İNGİLİZCE", "BURAK DEMİR" to "BİLİŞİM"),
        3 to listOf("CAN AYDIN" to "İNGİLİZCE", "CAN AYDIN" to "İNGİLİZCE", "MURAT KOÇ" to "MATEMATİK", "HASAN ÇELİK" to "DİN KÜLTÜRÜ",
            "ELİF ŞAHİN" to "FEN BİLİMLERİ", "ZEYNEP ARSLAN" to "TÜRKÇE", "AYŞE KURT" to "MÜZİK"),
        4 to listOf("AHMET YILDIZ" to "T.C. İNKILAP TARİHİ", "ZEYNEP ARSLAN" to "TÜRKÇE", "MURAT KOÇ" to "MATEMATİK",
            "MURAT KOÇ" to "MATEMATİK", "NUR ACAR" to "GÖRSEL SANATLAR", "ELİF ŞAHİN" to "FEN BİLİMLERİ", "HASAN ÇELİK" to "DİN KÜLTÜRÜ"),
        5 to listOf("ELİF ŞAHİN" to "FEN BİLİMLERİ", "MURAT KOÇ" to "MATEMATİK", "ZEYNEP ARSLAN" to "TÜRKÇE", "CAN AYDIN" to "İNGİLİZCE",
            "AHMET YILDIZ" to "T.C. İNKILAP TARİHİ", "SELİN ÖZ" to "BEDEN EĞİTİMİ", "SELİN ÖZ" to "BEDEN EĞİTİMİ"),
    )
    private val renkler = mapOf(
        "TÜRKÇE" to 0xFFE57373, "MATEMATİK" to 0xFF64B5F6, "FEN BİLİMLERİ" to 0xFF81C784, "İNGİLİZCE" to 0xFFFFB74D,
        "T.C. İNKILAP TARİHİ" to 0xFFBA68C8, "DİN KÜLTÜRÜ" to 0xFF4DB6AC,
    )
    private val gunAdlari = listOf("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma")

    private fun gun(fark: Long) = LocalDate.now().plusDays(fark)
    private fun iso(fark: Long) = gun(fark).toString()
    private fun tr(fark: Long) = gun(fark).format(DateTimeFormatter.ofPattern("dd.MM.yyyy"))

    fun anaVeri(): AnaVeri {
        val hucreler = hafta.flatMap { (g, dersler) ->
            dersler.mapIndexed { i, (ogretmen, ders) -> DersHucresi(g, i + 1, ders, ogretmen, renkler[ders] ?: 0xFF5B8C2A) }
        }
        return AnaVeri(
            DersProgrami(saatler, gunAdlari.map { it to "" }, hucreler),
            sinavlar = listOf(YaklasanSinav("LGS Deneme 5", tr(9), "SBS"), YaklasanSinav("Matematik 1. Yazılı", tr(12), "Yazılı")),
            duyurular = listOf("Veli toplantısı • Dönem sonu veli toplantımız cuma günü saat 15.00'te yapılacaktır.",
                "Kitap okuma etkinliği • Her sabah ilk derste 20 dakikalık okuma saatimiz devam ediyor."),
            etkinlikler = emptyList(),
        )
    }

    fun profil() = Profil(
        ad = "Deniz Yılmaz", sinif = "8-A", numara = "1207", veli = "", rol = "Öğrenci",
        okul = "Örnek Ortaokulu (örnek hesap)", foto = null,
        alanlar = listOf("İsim Soyisim" to "Deniz Yılmaz", "Sınıf" to "8-A", "Numara" to "1207"),
    )

    fun odevler(): List<Odev> {
        fun o(id: Int, baslik: String, ders: String, ogr: String, bitis: Long, bitti: Boolean) = Odev(
            id, baslik, ders, ogr, "Ödev", iso(bitis - 7), iso(bitis), if (bitti) "Teslim edildi" else "Teslim edilmedi",
            if (bitti) 1 else 0, "", !bitti, false, true,
        )
        return listOf(
            o(1, "Üslü ifadeler alıştırmaları (s. 42-45)", "MATEMATİK", "MURAT KOÇ", 1, false),
            o(2, "DNA ve genetik kod kavram haritası", "FEN BİLİMLERİ", "ELİF ŞAHİN", 3, false),
            o(3, "Okuduğun kitabın özeti", "TÜRKÇE", "ZEYNEP ARSLAN", 6, false),
            o(4, "Unit 4 – Online Friendship kelime listesi", "İNGİLİZCE", "CAN AYDIN", 8, false),
            o(5, "Bir Kahraman Doğuyor ünitesi soruları", "T.C. İNKILAP TARİHİ", "AHMET YILDIZ", -2, true),
            o(6, "Kareköklü ifadeler test 3", "MATEMATİK", "MURAT KOÇ", -6, true),
        )
    }

    fun odevDetay() = OdevDetay(
        "Bu örnek hesaptaki bir ödevdir. Gerçek hesabında öğretmeninin yazdığı açıklama ve ekler burada görünür.", "", emptyList(),
    )

    fun sinavlar(): SinavOzeti {
        fun s(ad: String, gunOnce: Long, puan: Double, net: Double, d: Int, y: Int, sinif: String, genel: String) =
            Sinav(ad, tr(-gunOnce), "Deneme", puan, net, d, y, 90 - d - y, 90, net * 100 / 90, genel, sinif)
        val liste = listOf(
            s("LGS Deneme 4", 6, 463.15, 80.33, 82, 5, "2", "9"),
            s("LGS Deneme 3", 20, 447.9, 76.67, 80, 10, "4", "17"),
            s("LGS Deneme 2", 41, 428.6, 72.0, 76, 12, "6", "28"),
            s("LGS Deneme 1", 62, 401.25, 66.33, 71, 14, "9", "41"),
        )
        val dersler = listOf(DersBasari("Türkçe", 85.0), DersBasari("Matematik", 78.0), DersBasari("Fen Bilimleri", 80.0),
            DersBasari("İnkılap Tarihi", 88.0), DersBasari("Din Kültürü", 90.0), DersBasari("İngilizce", 92.0))
        return SinavOzeti(liste, liste.map { it.puan }.average(), liste.first().puan, liste[0].puan - liste[1].puan,
            dersler.maxBy { it.oran }, dersler.minBy { it.oran }, dersler)
    }

    /** Örnek karne: her deneme için sabit (ada göre tohumlanmış) cevap anahtarı, işaretlemeler ve konu analizi */
    fun sinavDetayi(s: Sinav): SinavDetayi {
        val rnd = kotlin.random.Random(s.ad.hashCode())
        val sorular = listOf(20, 20, 10, 20, 10, 10)
        val ortalamalar = listOf(13.4, 10.9, 7.1, 12.8, 7.4, 7.0)
        val konuAdlari = listOf(
            listOf("Sözcükte Anlam", "Cümlede Anlam", "Paragrafta Ana Düşünce", "Sözel Mantık", "Fiilimsiler"),
            listOf("Çarpanlar ve Katlar", "Üslü İfadeler", "Kareköklü İfadeler", "Veri Analizi", "Olasılık"),
            listOf("Kader İnancı", "Zekat ve Sadaka"),
            listOf("Mevsimler ve İklim", "DNA ve Genetik Kod", "Basınç", "Madde ve Endüstri"),
            listOf("Kültür ve Miras", "Üretim, Dağıtım ve Tüketim"),
            listOf("Friendship", "Teen Life"),
        )
        var kalanDogru = s.dogru
        var kalanYanlis = s.yanlis
        val dersler = mutableListOf<DersSonucu>()
        val konular = mutableListOf<KonuSonucu>()
        SinavKarnesi.KARNE_DERSLERI.forEachIndexed { i, ad ->
            val soru = sorular[i]
            val dogru = if (i == 5) kalanDogru.coerceIn(0, soru) else minOf(soru, (s.dogru * soru + 45) / 90).coerceAtMost(kalanDogru)
            val yanlis = if (i == 5) kalanYanlis.coerceIn(0, soru - dogru) else minOf(soru - dogru, (s.yanlis * soru + 45) / 90).coerceAtMost(kalanYanlis)
            kalanDogru -= dogru; kalanYanlis -= yanlis
            val durumlar = (List(dogru) { 'd' } + List(yanlis) { 'y' } + List(soru - dogru - yanlis) { 'b' }).shuffled(rnd)
            val cevaplar = durumlar.mapIndexed { n, d ->
                val k = "ABCD"[rnd.nextInt(4)]
                Cevap(n + 1, k.toString(), when (d) { 'd' -> k.toString(); 'y' -> "ABCD".filter { it != k }[rnd.nextInt(3)].toString(); else -> "" }, d)
            }
            dersler.add(DersSonucu(ad, soru, dogru, yanlis, Math.round((dogru - yanlis / 3.0) * 100) / 100.0, ortalamalar[i], cevaplar))
            val adlar = konuAdlari[i]
            adlar.forEachIndexed { j, konu ->
                val parca = durumlar.filterIndexed { n, _ -> n % adlar.size == j }
                val dg = parca.count { it == 'd' }
                konular.add(KonuSonucu(ad, konu, parca.size, dg, parca.count { it == 'y' }, dg * 100 / parca.size))
            }
        }
        return SinavDetayi(ortalamalar.sum(), 28, 164, "A", dersler, konular)
    }

    fun mesajlar() = Kutular(
        gelen = listOf(Mesaj(1, "Murat Koç", "Deneme sonuçları", "Merhaba, son denemede matematik netin yükselmiş, tebrikler!",
            "${tr(-1)} 10:20", false, false, 0, 0)),
        giden = emptyList(), okunmamis = 1,
    )

    const val MESAJ_ICERIGI = "Merhaba, son denemede matematik netin yükselmiş, tebrikler! Böyle devam et.\n\nMurat Koç"

    fun devamsizlik() = Devamsizlik(
        listOf("Geldi" to 412, "Gelmedi (Özürlü)" to 6, "Geç geldi" to 2), emptyList(), "1. Dönem",
    )

    fun ogretmenler() = hafta.values.flatten().distinct().map { (ad, ders) -> Ogretmen(ad, ders) }.sortedBy { it.ders }
}
