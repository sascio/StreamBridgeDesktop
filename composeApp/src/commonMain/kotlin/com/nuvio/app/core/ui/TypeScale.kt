package com.nuvio.app.core.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight

data class StreamBridgeTypeScale(
    val labelXs: TextStyle,
    val labelSm: TextStyle,
    val bodySm: TextStyle,
    val bodyMd: TextStyle,
    val bodyLg: TextStyle,
    val titleSm: TextStyle,
    val titleMd: TextStyle,
    val titleLg: TextStyle,
    val displaySm: TextStyle,
    val displayMd: TextStyle,
)

internal val LocalStreamBridgeTypeScale = staticCompositionLocalOf {
    StreamBridgeTypeScale(
        labelXs = TextStyle(fontSize = StreamBridgeTokens.Type.labelXs, lineHeight = StreamBridgeTokens.LineHeight.labelXs, fontWeight = FontWeight.Medium),
        labelSm = TextStyle(fontSize = StreamBridgeTokens.Type.labelSm, lineHeight = StreamBridgeTokens.LineHeight.labelSm, fontWeight = FontWeight.Medium),
        bodySm = TextStyle(fontSize = StreamBridgeTokens.Type.bodySm, lineHeight = StreamBridgeTokens.LineHeight.bodySm, fontWeight = FontWeight.Normal),
        bodyMd = TextStyle(fontSize = StreamBridgeTokens.Type.bodyMd, lineHeight = StreamBridgeTokens.LineHeight.bodyMd, fontWeight = FontWeight.Normal),
        bodyLg = TextStyle(fontSize = StreamBridgeTokens.Type.bodyLg, lineHeight = StreamBridgeTokens.LineHeight.bodyLg, fontWeight = FontWeight.Medium),
        titleSm = TextStyle(fontSize = StreamBridgeTokens.Type.titleSm, lineHeight = StreamBridgeTokens.LineHeight.titleSm, fontWeight = FontWeight.Bold),
        titleMd = TextStyle(fontSize = StreamBridgeTokens.Type.titleMd, lineHeight = StreamBridgeTokens.LineHeight.titleMd, fontWeight = FontWeight.Bold),
        titleLg = TextStyle(fontSize = StreamBridgeTokens.Type.titleLg, lineHeight = StreamBridgeTokens.LineHeight.titleLg, fontWeight = FontWeight.Bold),
        displaySm = TextStyle(fontSize = StreamBridgeTokens.Type.displaySm, lineHeight = StreamBridgeTokens.LineHeight.displaySm, fontWeight = FontWeight.ExtraBold),
        displayMd = TextStyle(fontSize = StreamBridgeTokens.Type.displayMd, lineHeight = StreamBridgeTokens.LineHeight.displayMd, fontWeight = FontWeight.ExtraBold),
    )
}

val MaterialTheme.nuvioTypeScale: StreamBridgeTypeScale
    @Composable
    get() = LocalStreamBridgeTypeScale.current
