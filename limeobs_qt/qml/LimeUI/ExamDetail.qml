import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

// Tek sınavın ayrıntılı karnesi: genel sonuç ve sıralamalar; sekmelerde ders netleri (ortalamayla),
// soru soru cevap anahtarı ve konu analizi (çalışılması gereken konular).
Popup {
    id: root
    property var exam: null
    property string tab: "lessons"
    property bool onlyMistakes: false

    readonly property var lessons: exam ? exam.lessons : []
    readonly property var answered: lessons.filter(l => l.answers && l.answers.length > 0)
    readonly property var topics: exam && exam.topics ? exam.topics : []
    readonly property var weakTopics: topics.filter(t => t.rate < 70).sort((a, b) => a.rate - b.rate || b.q - a.q)
    readonly property var topicGroups: {
        const groups = []
        const byName = {}
        for (const t of topics) {
            if (!byName[t.lesson]) { byName[t.lesson] = { name: t.lesson, items: [] }; groups.push(byName[t.lesson]) }
            byName[t.lesson].items.push(t)
        }
        return groups
    }
    readonly property var tabs: {
        const t = [{ value: "lessons", label: qsTr("Dersler") }]
        if (answered.length > 0) t.push({ value: "answers", label: qsTr("Cevap anahtarı") })
        if (topics.length > 0) t.push({ value: "topics", label: qsTr("Konu analizi") })
        return t
    }

    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(760, parent ? parent.width - 48 : 760)
    height: Math.min(contentItem.implicitHeight + 44, parent ? parent.height - 48 : 720)
    modal: true
    onExamChanged: {
        if (exam) { tab = "lessons"; onlyMistakes = false; open() } else close()
    }
    padding: 22
    background: Rectangle {
        radius: Theme.radiusLg
        color: Theme.elevated
        border.width: 1
        border.color: Theme.border
    }

    function fmt(v) { return Number(v).toFixed(2).replace(/\.?0+$/, "").replace(".", ",") }
    function rankNote(size) { return size > 0 ? qsTr("%1 öğrenci içinde").arg(size) : "" }

    component SectionTitle: Text {
        Layout.fillWidth: true
        Layout.topMargin: 6
        wrapMode: Text.WordWrap
        font.family: Theme.font
        font.pixelSize: Theme.fontUi
        font.weight: Font.DemiBold
        color: Theme.text
    }
    component Hint: Text {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        font.family: Theme.font
        font.pixelSize: Theme.fontCaption
        color: Theme.textFaint
    }
    component LegendDot: Row {
        property color fill
        property string label
        spacing: 6
        Rectangle { width: 12; height: 12; radius: 4; color: parent.fill; anchors.verticalCenter: parent.verticalCenter }
        Text {
            text: parent.label
            font.family: Theme.font
            font.pixelSize: Theme.fontCaption
            color: Theme.textMuted
        }
    }

    contentItem: ColumnLayout {
        spacing: 12
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2
                Text {
                    Layout.fillWidth: true
                    text: root.exam ? root.exam.name : ""
                    wrapMode: Text.WordWrap
                    font.family: Theme.font
                    font.pixelSize: Theme.fontTitle
                    font.weight: Font.DemiBold
                    color: Theme.text
                }
                Text {
                    text: !root.exam ? "" : root.exam.booklet
                          ? qsTr("%1 • %2 kitapçığı").arg(root.exam.date).arg(root.exam.booklet) : root.exam.date
                    font.family: Theme.font
                    font.pixelSize: Theme.fontSmall
                    color: Theme.textMuted
                }
            }
            IconButton { iconName: "x"; tip: qsTr("Kapat"); onClicked: root.close() }
        }

        GridLayout {
            Layout.fillWidth: true
            columns: 4
            columnSpacing: 10
            StatTile { label: qsTr("Puan"); value: root.exam ? root.fmt(root.exam.point) : "" }
            StatTile {
                label: qsTr("Net")
                value: root.exam ? root.fmt(root.exam.net) : ""
                note: root.exam && root.exam.avgNet ? qsTr("Ortalama %1").arg(root.fmt(root.exam.avgNet)) : ""
                good: root.exam !== null && root.exam.avgNet > 0 && root.exam.net >= root.exam.avgNet
            }
            StatTile {
                label: qsTr("Sınıf sırası")
                value: root.exam && root.exam.classRank ? String(root.exam.classRank) : "–"
                note: root.exam && root.exam.classRank ? root.rankNote(root.exam.classSize) : ""
            }
            StatTile {
                label: qsTr("Okul sırası")
                value: root.exam && root.exam.schoolRank ? String(root.exam.schoolRank) : "–"
                note: root.exam && root.exam.schoolRank ? root.rankNote(root.exam.schoolSize) : ""
            }
        }

        // ODS sınavlarında Türkiye / il / ilçe / kurum / şube dereceleri
        Flow {
            Layout.fillWidth: true
            visible: !!(root.exam && root.exam.ranks && root.exam.ranks.length)
            spacing: 8
            Repeater {
                model: root.exam && root.exam.ranks ? root.exam.ranks : []
                delegate: Rectangle {
                    required property var modelData
                    width: rankText.implicitWidth + 20
                    height: 30
                    radius: 15
                    color: Theme.surfaceAlt
                    border.width: 1
                    border.color: Theme.border
                    Text {
                        id: rankText
                        anchors.centerIn: parent
                        text: modelData.of ? qsTr("%1: <b>%2</b> / %3").arg(modelData.label).arg(modelData.rank).arg(modelData.of)
                                           : qsTr("%1: <b>%2</b>").arg(modelData.label).arg(modelData.rank)
                        textFormat: Text.StyledText
                        font.family: Theme.font
                        font.pixelSize: Theme.fontSmall
                        font.features: { "tnum": 1 }
                        color: Theme.text
                    }
                }
            }
        }

        Segmented {
            visible: root.tabs.length > 1
            model: root.tabs
            value: root.tab
            onPicked: v => root.tab = v
        }

        ScrollView {
            id: scroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.minimumHeight: 120
            Layout.preferredHeight: body.implicitHeight + 4
            contentWidth: availableWidth
            clip: true

            ColumnLayout {
                id: body
                width: scroll.availableWidth
                spacing: 8

                // ---- Dersler ----
                ColumnLayout {
                    visible: root.tab === "lessons"
                    Layout.fillWidth: true
                    spacing: 0
                    Repeater {
                        model: root.lessons
                        delegate: LessonBar {
                            required property var modelData
                            required property int index
                            showDivider: index > 0
                            name: modelData.name
                            detail: qsTr("%1 soru • D %2 • Y %3 • B %4").arg(modelData.q).arg(modelData.d)
                                    .arg(modelData.y).arg(modelData.b)
                                    + (modelData.avg ? qsTr(" • Ort. %1").arg(root.fmt(modelData.avg)) : "")
                            value: root.fmt(modelData.net)
                            ratio: modelData.q ? modelData.net / modelData.q : 0
                            mark: modelData.avg && modelData.q ? modelData.avg / modelData.q : -1
                        }
                    }
                    Hint {
                        Layout.topMargin: 6
                        visible: root.lessons.some(l => l.avg)
                        text: qsTr("Çubuk netinin soru sayısına oranını, üzerindeki çizgi ortalama neti gösterir.")
                    }
                    EmptyText {
                        visible: root.lessons.length === 0
                        text: qsTr("Bu sınavın ders bazında karnesi henüz yayınlanmamış.")
                    }
                }

                // ---- Cevap anahtarı ----
                ColumnLayout {
                    visible: root.tab === "answers"
                    Layout.fillWidth: true
                    spacing: 8
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 14
                        OCheckBox {
                            text: qsTr("Yalnız yanlış ve boşlar")
                            checked: root.onlyMistakes
                            onClicked: root.onlyMistakes = checked
                        }
                        Item { Layout.fillWidth: true }
                        LegendDot { fill: Theme.accentSoft; label: qsTr("Doğru") }
                        LegendDot { fill: Theme.dangerSoft; label: qsTr("Yanlış") }
                        LegendDot { fill: Theme.surfaceAlt; label: qsTr("Boş") }
                    }
                    Repeater {
                        model: root.answered
                        delegate: ColumnLayout {
                            id: lessonBlock
                            required property var modelData
                            readonly property var shown: root.onlyMistakes
                                                         ? modelData.answers.filter(a => a.state === "y" || a.state === "b")
                                                         : modelData.answers
                            Layout.fillWidth: true
                            spacing: 8
                            SectionTitle {
                                text: qsTr("%1  <font color=\"%6\">%2 soru • D %3 • Y %4 • B %5</font>")
                                      .arg(lessonBlock.modelData.name).arg(lessonBlock.modelData.q)
                                      .arg(lessonBlock.modelData.d).arg(lessonBlock.modelData.y)
                                      .arg(lessonBlock.modelData.b).arg(Theme.textFaint)
                                textFormat: Text.StyledText
                            }
                            Flow {
                                Layout.fillWidth: true
                                spacing: 6
                                Repeater {
                                    model: lessonBlock.shown
                                    delegate: Rectangle {
                                        id: cell
                                        required property var modelData
                                        readonly property color tone: modelData.state === "d" ? Theme.accent
                                                                      : modelData.state === "y" ? Theme.danger : Theme.textFaint
                                        width: 54
                                        height: 58
                                        radius: Theme.radiusSm
                                        color: modelData.state === "d" ? Theme.accentSoft
                                               : modelData.state === "y" ? Theme.dangerSoft : Theme.surfaceAlt
                                        border.width: 1
                                        border.color: Qt.rgba(tone.r, tone.g, tone.b, 0.35)
                                        Accessible.name: qsTr("Soru %1, doğru cevap %2, %3").arg(modelData.n).arg(modelData.key)
                                                         .arg(modelData.state === "d" ? qsTr("doğru")
                                                              : modelData.state === "y" ? qsTr("yanlış, senin cevabın %1").arg(modelData.mine)
                                                              : modelData.state === "i" ? qsTr("iptal") : qsTr("boş"))
                                        Column {
                                            anchors.centerIn: parent
                                            spacing: 1
                                            Text {
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                text: cell.modelData.n
                                                font.family: Theme.font
                                                font.pixelSize: Theme.fontCaption - 1
                                                color: Theme.textFaint
                                            }
                                            Text {
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                text: cell.modelData.key
                                                font.family: Theme.font
                                                font.pixelSize: Theme.fontBody
                                                font.weight: Font.Bold
                                                color: cell.modelData.state === "b" || cell.modelData.state === "i" ? Theme.textMuted : cell.tone
                                            }
                                            Text {
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                text: cell.modelData.state === "y" ? qsTr("sen %1").arg(cell.modelData.mine)
                                                      : cell.modelData.state === "b" ? qsTr("boş")
                                                      : cell.modelData.state === "i" ? qsTr("iptal") : "✓"
                                                font.family: Theme.font
                                                font.pixelSize: Theme.fontCaption - 1
                                                color: cell.tone
                                            }
                                        }
                                    }
                                }
                            }
                            Hint {
                                visible: lessonBlock.shown.length === 0
                                text: qsTr("Bu derste yanlış ya da boş yok.")
                            }
                        }
                    }
                    Hint {
                        Layout.topMargin: 4
                        text: qsTr("Kutudaki büyük harf doğru cevaptır; yanlışlarda altında senin işaretlediğin şık yazar.")
                    }
                }

                // ---- Konu analizi ----
                ColumnLayout {
                    visible: root.tab === "topics"
                    Layout.fillWidth: true
                    spacing: 8

                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: weakCol.implicitHeight + 28
                        radius: Theme.radius
                        color: root.weakTopics.length > 0 ? Theme.dangerSoft : Theme.accentSoft
                        ColumnLayout {
                            id: weakCol
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            anchors.margins: 14
                            spacing: 6
                            Text {
                                Layout.fillWidth: true
                                text: root.weakTopics.length > 0 ? qsTr("Tekrar etmen gereken konular")
                                                                 : qsTr("Bütün konularda %70 ve üzeri başarı, harika!")
                                wrapMode: Text.WordWrap
                                font.family: Theme.font
                                font.pixelSize: Theme.fontUi
                                font.weight: Font.DemiBold
                                color: root.weakTopics.length > 0 ? Theme.danger : Theme.accent
                            }
                            Repeater {
                                model: root.weakTopics.slice(0, 8)
                                delegate: RowLayout {
                                    required property var modelData
                                    Layout.fillWidth: true
                                    spacing: 10
                                    Text {
                                        Layout.fillWidth: true
                                        text: qsTr("<b>%1</b> · %2").arg(modelData.lesson).arg(modelData.name)
                                        textFormat: Text.StyledText
                                        wrapMode: Text.WordWrap
                                        font.family: Theme.font
                                        font.pixelSize: Theme.fontSmall
                                        color: Theme.text
                                    }
                                    Text {
                                        text: qsTr("%1/%2 doğru").arg(modelData.d).arg(modelData.q)
                                        font.family: Theme.font
                                        font.pixelSize: Theme.fontSmall
                                        font.features: { "tnum": 1 }
                                        color: Theme.textMuted
                                    }
                                }
                            }
                        }
                    }

                    Repeater {
                        model: root.topicGroups
                        delegate: ColumnLayout {
                            id: group
                            required property var modelData
                            Layout.fillWidth: true
                            spacing: 0
                            SectionTitle { text: group.modelData.name; Layout.bottomMargin: 2 }
                            Repeater {
                                model: group.modelData.items
                                delegate: LessonBar {
                                    required property var modelData
                                    required property int index
                                    showDivider: index > 0
                                    name: modelData.name
                                    detail: qsTr("%1 soru • D %2 • Y %3 • B %4").arg(modelData.q).arg(modelData.d)
                                            .arg(modelData.y).arg(modelData.b)
                                    value: "%" + modelData.rate
                                    ratio: modelData.rate / 100
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
