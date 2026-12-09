import QtQuick

// Basit sütun grafiği: sütunlar sabit genişlikte ve ortalı (az sınavda da dağılmaz), en yüksek değer vurgu
// rengiyle, değer sütunun üstünde, etiket (ör. tarih) altında. labels verilmezse sıra numarası yazılır.
Item {
    id: root
    property var values: []
    property var labels: []
    readonly property real maxValue: values.length ? Math.max(...values) : 1
    readonly property real minValue: values.length ? Math.min(...values) : 0
    // Taban: farklar görünsün diye en düşük değerin biraz altı; tek değerde ya da hepsi eşitken yarım sütun
    readonly property real floor: maxValue > minValue ? Math.max(0, minValue - (maxValue - minValue) * 0.6 - 10)
                                                      : Math.max(0, minValue / 2)
    readonly property real slot: values.length
                                 ? Math.min(96, (width - row.spacing * (values.length - 1)) / values.length) : 0

    Accessible.role: Accessible.Chart
    Accessible.name: qsTr("Deneme puanları: %1").arg(values.join(", "))

    Row {
        id: row
        anchors.horizontalCenter: parent.horizontalCenter
        height: parent.height
        spacing: root.values.length > 12 ? 6 : 14
        Repeater {
            model: root.values
            delegate: Item {
                id: bar
                required property real modelData
                required property int index
                readonly property bool highest: modelData === root.maxValue
                width: root.slot
                height: row.height

                Text {
                    id: label
                    anchors.bottom: parent.bottom
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                    text: root.labels[bar.index] !== undefined ? root.labels[bar.index] : qsTr("%1.").arg(bar.index + 1)
                    font.family: Theme.font
                    font.pixelSize: Theme.fontCaption
                    color: Theme.textFaint
                }
                Rectangle {
                    id: column
                    anchors.bottom: label.top
                    anchors.bottomMargin: 4
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: Math.min(56, parent.width)
                    height: Math.max(6, (bar.height - 44) * (bar.modelData - root.floor)
                                        / Math.max(1, root.maxValue - root.floor))
                    radius: 6
                    color: bar.highest ? Theme.accent : Qt.rgba(Theme.accent.r, Theme.accent.g, Theme.accent.b, 0.35)
                }
                Text {
                    anchors.bottom: column.top
                    anchors.bottomMargin: 4
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: bar.modelData.toFixed(0)
                    font.family: Theme.font
                    font.pixelSize: Theme.fontCaption
                    font.weight: bar.highest ? Font.DemiBold : Font.Normal
                    font.features: { "tnum": 1 }
                    color: bar.highest ? Theme.text : Theme.textMuted
                }
            }
        }
    }
}
