package com.kagan.limeobs

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

private val Yesil = Color(0xFF2EA043)

private fun sayiMetni(v: Double) = "%.2f".format(v).trimEnd('0').trimEnd(',', '.')

/** Sınav kartına dokununca açılan ayrıntılı karne: ders netleri, cevap anahtarı ve konu analizi. */
@Composable
fun SinavDetaySayfasi(s: Sinav) {
    val obs = Obs.al(LocalContext.current)
    var detay by remember { mutableStateOf<SinavDetayi?>(null) }
    var hata by remember { mutableStateOf<String?>(null) }
    var sekme by rememberSaveable { mutableStateOf(0) }
    LaunchedEffect(s) {
        runCatching { obs.sinavDetayi(s) }.onSuccess { detay = it }.onFailure { hata = it.message ?: "Karne yüklenemedi." }
    }
    Column(
        Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).padding(bottom = 32.dp)
            .navigationBarsPadding(),
    ) {
        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            Rozet(s.kategori, renk = if (s.kategori == "Deneme") MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.tertiaryContainer)
            Rozet(s.tarih)
            detay?.kitapcik?.takeIf { it.isNotBlank() }?.let { Rozet("$it kitapçığı") }
        }
        Spacer(Modifier.height(6.dp))
        Text(s.ad, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(14.dp))
        val d = detay
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Kutucuk("Puan", "%.2f".format(s.puan), null, Modifier.weight(1f))
            Kutucuk(
                "Net", sayiMetni(s.net), d?.ortalamaNet?.let { "ort. ${sayiMetni(it)}" }, Modifier.weight(1f),
                iyi = d?.ortalamaNet?.let { s.net >= it } == true,
            )
            Kutucuk("Sınıf", s.sinifSira.takeIf { it.isNotBlank() && it != "0" && it != "null" } ?: "–",
                d?.sinifMevcut?.takeIf { it > 0 }?.let { "/ $it" }, Modifier.weight(1f))
            Kutucuk("Okul", s.genelSira.takeIf { it.isNotBlank() && it != "0" && it != "null" } ?: "–",
                d?.okulMevcut?.takeIf { it > 0 }?.let { "/ $it" }, Modifier.weight(1f))
        }
        // ODS: Türkiye / il / ilçe / kurum / şube dereceleri
        if (!d?.dereceler.isNullOrEmpty()) {
            Spacer(Modifier.height(10.dp))
            DereceSatiri(d!!.dereceler)
        }
        Spacer(Modifier.height(14.dp))
        when {
            d != null -> {
                val cevapli = d.dersler.filter { it.cevaplar.isNotEmpty() }
                val sekmeler = buildList {
                    add(0 to "Dersler")
                    if (cevapli.isNotEmpty()) add(1 to "Cevaplar")
                    if (d.konular.isNotEmpty()) add(2 to "Konular")
                }
                if (sekmeler.size > 1) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        sekmeler.forEach { (no, ad) -> FilterChip(sekme == no, { sekme = no }, { Text(ad) }) }
                    }
                    Spacer(Modifier.height(10.dp))
                }
                when (sekmeler.firstOrNull { it.first == sekme }?.first ?: 0) {
                    0 -> DerslerSekmesi(d.dersler)
                    1 -> CevaplarSekmesi(cevapli)
                    2 -> KonularSekmesi(d.konular)
                }
            }
            hata != null -> Text(hata!!, color = MaterialTheme.colorScheme.error)
            else -> Box(Modifier.fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun DereceSatiri(dereceler: List<Derece>) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        dereceler.forEach { r ->
            Rozet(if (r.toplam > 0) "${r.ad}: ${r.sira} / ${r.toplam}" else "${r.ad}: ${r.sira}")
        }
    }
}

@Composable
private fun Kutucuk(baslik: String, deger: String, alt: String?, modifier: Modifier, iyi: Boolean = false) {
    Column(
        modifier.clip(RoundedCornerShape(16.dp)).background(MaterialTheme.colorScheme.surfaceContainerHigh).padding(vertical = 10.dp, horizontal = 6.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
    ) {
        Text(baslik, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Text(deger, style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Black, maxLines = 1)
        if (alt != null) Text(alt, style = MaterialTheme.typography.labelSmall, color = if (iyi) Yesil else MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1)
    }
}

@Composable
private fun OranCubugu(oran: Float, renk: Color, isaret: Float? = null) {
    Box(Modifier.fillMaxWidth().height(14.dp), contentAlignment = Alignment.CenterStart) {
        LinearProgressIndicator(
            progress = { oran.coerceIn(0f, 1f) },
            modifier = Modifier.fillMaxWidth().height(8.dp).clip(RoundedCornerShape(50)),
            color = renk, trackColor = renk.copy(alpha = 0.15f), strokeCap = StrokeCap.Round, gapSize = 0.dp,
            drawStopIndicator = {},
        )
        if (isaret != null) {
            Row(Modifier.fillMaxWidth()) {
                if (isaret > 0f) Spacer(Modifier.weight(isaret.coerceIn(0.001f, 1f)))
                Box(Modifier.width(2.dp).height(14.dp).background(MaterialTheme.colorScheme.onSurface.copy(alpha = 0.6f)))
                if (isaret < 1f) Spacer(Modifier.weight((1f - isaret).coerceIn(0.001f, 1f)))
            }
        }
    }
}

@Composable
private fun DerslerSekmesi(dersler: List<DersSonucu>) {
    if (dersler.isEmpty()) {
        Text("Bu sınavın ders bazında karnesi henüz yayınlanmamış.", color = MaterialTheme.colorScheme.onSurfaceVariant)
        return
    }
    Kart {
        dersler.forEachIndexed { i, l ->
            if (i > 0) Spacer(Modifier.height(14.dp))
            Row(verticalAlignment = Alignment.Bottom) {
                Column(Modifier.weight(1f)) {
                    Text(l.ad, fontWeight = FontWeight.SemiBold)
                    Text(
                        "${l.soru} soru • D ${l.dogru} • Y ${l.yanlis} • B ${l.bos}" + (l.ortalama?.let { " • Ort. ${sayiMetni(it)}" } ?: ""),
                        style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
                Text(sayiMetni(l.net), fontWeight = FontWeight.Bold, style = MaterialTheme.typography.titleMedium)
            }
            Spacer(Modifier.height(4.dp))
            OranCubugu(
                if (l.soru > 0) (l.net / l.soru).toFloat() else 0f, dersRengi(l.ad),
                l.ortalama?.takeIf { l.soru > 0 }?.let { (it / l.soru).toFloat() },
            )
        }
        if (dersler.any { it.ortalama != null }) {
            Spacer(Modifier.height(10.dp))
            Text("Dikey çizgi ortalama neti gösterir.", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun CevaplarSekmesi(dersler: List<DersSonucu>) {
    var yalnizHatalar by rememberSaveable { mutableStateOf(false) }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text("Yalnız yanlış ve boşlar", Modifier.weight(1f))
        Switch(yalnizHatalar, { yalnizHatalar = it })
    }
    Text(
        "Kutudaki büyük harf doğru cevap; yanlışlarda altında senin işaretlediğin şık yazar.",
        style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
    )
    dersler.forEach { l ->
        val gosterilen = if (yalnizHatalar) l.cevaplar.filter { it.durum == 'y' || it.durum == 'b' } else l.cevaplar
        Spacer(Modifier.height(14.dp))
        Row(verticalAlignment = Alignment.Bottom) {
            Text(l.ad, fontWeight = FontWeight.Bold, color = dersRengi(l.ad), modifier = Modifier.weight(1f))
            Text("D ${l.dogru} • Y ${l.yanlis} • B ${l.bos}", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Spacer(Modifier.height(6.dp))
        if (gosterilen.isEmpty()) {
            Text("Bu derste yanlış ya da boş yok.", style = MaterialTheme.typography.bodySmall, color = Yesil)
        } else {
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                gosterilen.forEach { CevapKutusu(it) }
            }
        }
    }
}

@Composable
private fun CevapKutusu(c: Cevap) {
    val hata = MaterialTheme.colorScheme.error
    val soluk = MaterialTheme.colorScheme.onSurfaceVariant
    val (zemin, ton) = when (c.durum) {
        'd' -> Yesil.copy(alpha = 0.14f) to Yesil
        'y' -> hata.copy(alpha = 0.14f) to hata
        else -> MaterialTheme.colorScheme.surfaceContainerHigh to soluk
    }
    val aciklama = when (c.durum) {
        'd' -> "doğru"
        'y' -> "yanlış, senin cevabın ${c.isaret}"
        'i' -> "iptal"
        else -> "boş"
    }
    Column(
        Modifier.size(width = 50.dp, height = 56.dp).clip(RoundedCornerShape(12.dp)).background(zemin)
            .border(1.dp, ton.copy(alpha = 0.35f), RoundedCornerShape(12.dp))
            .semantics { contentDescription = "Soru ${c.no}, doğru cevap ${c.anahtar}, $aciklama" },
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center,
    ) {
        Text("${c.no}", fontSize = 10.sp, color = soluk, lineHeight = 11.sp)
        Text(c.anahtar, fontWeight = FontWeight.Bold, fontSize = 17.sp, color = if (c.durum == 'd' || c.durum == 'y') ton else soluk, lineHeight = 19.sp)
        Text(
            when (c.durum) { 'd' -> "✓"; 'y' -> "sen ${c.isaret}"; 'i' -> "iptal"; else -> "boş" },
            fontSize = 10.sp, color = ton, lineHeight = 11.sp, textAlign = TextAlign.Center,
        )
    }
}

@Composable
private fun KonularSekmesi(konular: List<KonuSonucu>) {
    val zayif = konular.filter { it.oran < 70 }.sortedWith(compareBy<KonuSonucu> { it.oran }.thenByDescending { it.soru })
    Surface(
        shape = RoundedCornerShape(20.dp), modifier = Modifier.fillMaxWidth(),
        color = if (zayif.isNotEmpty()) MaterialTheme.colorScheme.errorContainer else Yesil.copy(alpha = 0.14f),
    ) {
        Column(Modifier.padding(16.dp)) {
            Text(
                if (zayif.isNotEmpty()) "Tekrar etmen gereken konular" else "Bütün konularda %70 ve üzeri başarı, harika!",
                fontWeight = FontWeight.Bold,
                color = if (zayif.isNotEmpty()) MaterialTheme.colorScheme.onErrorContainer else Yesil,
            )
            zayif.take(8).forEach { k ->
                Spacer(Modifier.height(6.dp))
                Row {
                    Text(
                        "${k.ders} · ${k.ad}", Modifier.weight(1f), style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onErrorContainer,
                    )
                    Spacer(Modifier.width(8.dp))
                    Text("${k.dogru}/${k.soru}", style = MaterialTheme.typography.bodyMedium, fontWeight = FontWeight.Bold,
                        color = MaterialTheme.colorScheme.onErrorContainer)
                }
            }
        }
    }
    konular.groupBy { it.ders }.forEach { (ders, liste) ->
        Spacer(Modifier.height(16.dp))
        Text(ders, fontWeight = FontWeight.Bold, color = dersRengi(ders))
        liste.forEach { k ->
            Spacer(Modifier.height(10.dp))
            Row(verticalAlignment = Alignment.Bottom) {
                Column(Modifier.weight(1f)) {
                    Text(k.ad, style = MaterialTheme.typography.bodyMedium)
                    Text("${k.soru} soru • D ${k.dogru} • Y ${k.yanlis} • B ${k.bos}", style = MaterialTheme.typography.labelSmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant)
                }
                Spacer(Modifier.width(8.dp))
                Text("%${k.oran}", fontWeight = FontWeight.Bold)
            }
            Spacer(Modifier.height(4.dp))
            OranCubugu(k.oran / 100f, if (k.oran >= 75) Yesil else if (k.oran >= 50) Color(0xFFD29922) else MaterialTheme.colorScheme.error)
        }
    }
}
