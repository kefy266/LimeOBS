package com.kagan.limeobs

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.StartOffset
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.core.animateFloat
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.draw.scale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

/** Kayıtlı hesapla açılışta gösterilen karşılama animasyonu (masaüstündeki Splash.qml'in eşi). */
@Composable
fun AcilisAnimasyonu() {
    val renk = MaterialTheme.colorScheme
    val logoOlcek = remember { Animatable(0.5f) }
    val logoSaydam = remember { Animatable(0f) }
    val yaziSaydam = remember { Animatable(0f) }
    val yaziKayma = remember { Animatable(16f) }
    LaunchedEffect(Unit) {
        launch { logoSaydam.animateTo(1f, tween(450, easing = FastOutSlowInEasing)) }
        logoOlcek.animateTo(1f, spring(dampingRatio = 0.45f, stiffness = 260f))
        launch { yaziSaydam.animateTo(1f, tween(400)) }
        yaziKayma.animateTo(0f, tween(400, easing = FastOutSlowInEasing))
    }
    val sonsuz = rememberInfiniteTransition(label = "acilis")
    val donus by sonsuz.animateFloat(0f, 360f, infiniteRepeatable(tween(6000, easing = LinearEasing)), label = "donus")
    val halkalar = (0..1).map { i ->
        sonsuz.animateFloat(
            0f, 1f,
            infiniteRepeatable(tween(1600, easing = FastOutSlowInEasing), RepeatMode.Restart, StartOffset(500 + i * 800)),
            label = "halka$i",
        )
    }
    val noktalar by sonsuz.animateFloat(0f, 4f, infiniteRepeatable(tween(1600, easing = LinearEasing)), label = "nokta")

    Box(Modifier.fillMaxSize().background(renk.background), contentAlignment = Alignment.Center) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Box(Modifier.size(220.dp), contentAlignment = Alignment.Center) {
                halkalar.forEach { h ->
                    val t = h.value
                    Box(
                        Modifier.size(104.dp).scale(1f + t).alpha(0.45f * (1f - t))
                            .border(2.dp, renk.primary, CircleShape)
                    )
                }
                Box(
                    Modifier.size(104.dp).scale(logoOlcek.value).alpha(logoSaydam.value)
                        .background(renk.primaryContainer, CircleShape)
                )
                Image(
                    painterResource(R.drawable.logo), null,
                    Modifier.size(72.dp).scale(logoOlcek.value).alpha(logoSaydam.value).rotate(donus),
                )
            }
            Column(
                Modifier.offset(y = (-20 + yaziKayma.value).dp).alpha(yaziSaydam.value),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                Text("LimeOBS", fontSize = 26.sp, fontWeight = FontWeight.Bold, color = renk.onBackground)
                Text(
                    "Giriş yapılıyor" + ".".repeat(noktalar.toInt().coerceIn(0, 3)).padEnd(3, ' '),
                    style = MaterialTheme.typography.bodySmall, color = renk.onSurfaceVariant,
                )
            }
            Spacer(Modifier.height(40.dp))
        }
    }
}
