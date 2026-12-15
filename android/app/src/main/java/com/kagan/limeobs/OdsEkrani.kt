package com.kagan.limeobs

import androidx.compose.foundation.clickable
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.MoreVert
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExposedDropdownMenuBox
import androidx.compose.material3.ExposedDropdownMenuDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MenuAnchorType
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.launch
import java.util.Locale

/** Sınavlar ekranının başındaki Akbim ODS kartı: bağlı değilse bağla düğmesi, bağlıysa kurum ve kaldır. */
@Composable
fun OdsKarti(obs: Obs, bagla: () -> Unit, kaldirildi: () -> Unit) {
    if (obs.ornekHesap || obs.odsGirisi) return  // yalnız-ODS girişinde bağlantı üst çubuktan yönetilir
    val bilgi = obs.ods.bilgi
    Kart {
        Text("Akbim ODS", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(4.dp))
        if (bilgi == null) {
            Text(
                "Yayınevi ve kurum denemelerinin (ör. okul.ozdebir.net) sonuçlarını, cevap anahtarını ve Türkiye/il/ilçe/kurum " +
                    "derecelerini buraya getir.",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Spacer(Modifier.height(8.dp))
            Button(onClick = bagla) { Text("ODS hesabını bağla") }
        } else {
            Text(
                bilgi.kurumAd.ifBlank { bilgi.adres.removePrefix("https://") } + " • ODS sınavları listede",
                style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            TextButton(onClick = { obs.ods.kaldir(); kaldirildi() }) { Text("Bağlantıyı kaldır") }
        }
    }
}

/** ODS bağlama: adres → il → kurum (aramalı) → sınıf seviyesi → öğrenci no / T.C. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun OdsBaglaSayfasi(ods: OdsBaglanti, girisIcin: Boolean = false, bitti: () -> Unit) {
    val kapsam = rememberCoroutineScope()
    var adres by remember { mutableStateOf(OdsBaglanti.VARSAYILAN_ADRES) }
    var iller by remember { mutableStateOf<List<OdsBaglanti.Secenek>>(emptyList()) }
    var il by remember { mutableStateOf<OdsBaglanti.Secenek?>(null) }
    var kurumlar by remember { mutableStateOf<List<OdsBaglanti.Secenek>>(emptyList()) }
    var kurum by remember { mutableStateOf<OdsBaglanti.Secenek?>(null) }
    var arama by remember { mutableStateOf("") }
    var seviye by remember { mutableStateOf<String?>(null) }
    var numara by remember { mutableStateOf("") }
    var hata by remember { mutableStateOf<String?>(null) }
    var yukleniyor by remember { mutableStateOf(false) }
    var calisiyor by remember { mutableStateOf(false) }
    var ilAcik by remember { mutableStateOf(false) }
    var seviyeAcik by remember { mutableStateOf(false) }
    var adresSurum by remember { mutableStateOf(0) }
    val tr = Locale("tr")

    LaunchedEffect(adresSurum) {
        yukleniyor = true; hata = null; il = null; kurum = null; kurumlar = emptyList()
        runCatching { ods.iller(adres) }.onSuccess { iller = it }.onFailure { hata = "ODS adresine ulaşılamadı. Adresi kontrol et." }
        yukleniyor = false
    }
    LaunchedEffect(il) {
        val secilen = il ?: return@LaunchedEffect
        yukleniyor = true; kurum = null; kurumlar = emptyList()
        runCatching { ods.kurumlar(adres, secilen.deger) }.onSuccess { kurumlar = it }.onFailure { hata = "Kurum listesi alınamadı." }
        yukleniyor = false
    }

    Column(
        Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(horizontal = 20.dp).padding(bottom = 24.dp)
            .navigationBarsPadding().imePadding(),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Text(if (girisIcin) "Akbim ODS ile giriş yap" else "ODS hesabını bağla", style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold)
        Text(
            "Akbim ODS (Online Değerlendirme Sistemi) yayınevi ve kurum denemelerinin sonuçlarını gösterir. Bilgiler yalnızca bu " +
                "telefonda, şifrelenerek saklanır.",
            style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        OutlinedTextField(
            adres, { adres = it }, Modifier.fillMaxWidth(), label = { Text("ODS adresi") }, singleLine = true,
            enabled = !calisiyor,
            trailingIcon = { TextButton(onClick = { adresSurum++ }) { Text("Yükle") } },
        )
        ExposedDropdownMenuBox(ilAcik, { if (iller.isNotEmpty() && !calisiyor) ilAcik = it }) {
            OutlinedTextField(
                il?.ad ?: "", {}, Modifier.fillMaxWidth().menuAnchor(MenuAnchorType.PrimaryNotEditable),
                readOnly = true, label = { Text("İl") }, placeholder = { Text(if (yukleniyor && iller.isEmpty()) "Yükleniyor…" else "İl seç") },
                trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(ilAcik) },
            )
            ExposedDropdownMenu(ilAcik, { ilAcik = false }) {
                iller.forEach { s -> DropdownMenuItem({ Text(s.ad) }, { il = s; arama = ""; ilAcik = false }) }
            }
        }
        if (il != null) {
            OutlinedTextField(
                arama, { arama = it }, Modifier.fillMaxWidth(), singleLine = true, enabled = !calisiyor,
                label = { Text("Kurum") },
                placeholder = { Text(if (yukleniyor) "Kurumlar yükleniyor…" else "Okulunun adını yaz") },
            )
            val q = arama.trim().lowercase(tr)
            if (q.isNotEmpty()) {
                kurumlar.filter { it.ad.lowercase(tr).contains(q) }.take(30).forEach { k ->
                    Text(
                        k.ad, Modifier.fillMaxWidth().clickable { kurum = k; arama = "" }.padding(vertical = 10.dp, horizontal = 4.dp),
                        style = MaterialTheme.typography.bodyMedium,
                    )
                    HorizontalDivider()
                }
            }
            kurum?.let { Text("Seçilen: ${it.ad}", color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.SemiBold) }
        }
        ExposedDropdownMenuBox(seviyeAcik, { if (!calisiyor) seviyeAcik = it }) {
            OutlinedTextField(
                seviye?.let { if (it == "12") "12. sınıf / mezun" else "$it. sınıf" } ?: "", {},
                Modifier.fillMaxWidth().menuAnchor(MenuAnchorType.PrimaryNotEditable), readOnly = true,
                label = { Text("Sınıf seviyesi") }, trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(seviyeAcik) },
            )
            ExposedDropdownMenu(seviyeAcik, { seviyeAcik = false }) {
                (4..12).forEach { n ->
                    DropdownMenuItem({ Text(if (n == 12) "12. sınıf / mezun" else "$n. sınıf") }, { seviye = "$n"; seviyeAcik = false })
                }
            }
        }
        OutlinedTextField(
            numara, { numara = it.filter(Char::isDigit) }, Modifier.fillMaxWidth(), singleLine = true, enabled = !calisiyor,
            label = { Text("Öğrenci no veya T.C. kimlik no") },
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
        )
        hata?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            if (calisiyor || yukleniyor) CircularProgressIndicator(Modifier.size(22.dp), strokeWidth = 2.dp)
            Spacer(Modifier.weight(1f))
            Button(
                enabled = !calisiyor && il != null && kurum != null && seviye != null && numara.isNotBlank(),
                onClick = {
                    calisiyor = true; hata = null
                    kapsam.launch {
                        runCatching { ods.bagla(adres, il!!.deger, kurum!!.deger, kurum!!.ad, seviye!!, numara, bagimsiz = girisIcin) }
                            .onSuccess { bitti() }
                            .onFailure { hata = it.message ?: "ODS'e bağlanılamadı." }
                        calisiyor = false
                    }
                },
            ) { Text(if (calisiyor) "Bağlanıyor…" else if (girisIcin) "Giriş yap" else "Bağla") }
        }
    }
}

/** OBS hesabı olmadan yalnızca Akbim ODS ile girilince: tek ekran (ODS sınavları), OBS'i bağlama ve çıkış. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun OdsYalnizEkran(obs: Obs, obsBagla: () -> Unit, cikis: () -> Unit) {
    var menu by remember { mutableStateOf(false) }
    androidx.compose.material3.Scaffold(
        topBar = {
            androidx.compose.material3.TopAppBar(
                title = {
                    Column {
                        Text("ODS Sınavları", fontWeight = FontWeight.Bold)
                        obs.ods.bilgi?.kurumAd?.takeIf { it.isNotBlank() }?.let {
                            Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1)
                        }
                    }
                },
                actions = {
                    androidx.compose.material3.IconButton(onClick = { menu = true }) {
                        androidx.compose.material3.Icon(Icons.Outlined.MoreVert, "Menü")
                    }
                    androidx.compose.material3.DropdownMenu(menu, { menu = false }) {
                        DropdownMenuItem({ Text("Okul OBS hesabını da bağla") }, { menu = false; obsBagla() })
                        DropdownMenuItem({ Text("Çıkış yap") }, { menu = false; cikis() })
                    }
                },
            )
        },
    ) { ic ->
        androidx.compose.foundation.layout.Box(Modifier.padding(ic)) { SinavlarEkrani() }
    }
}
