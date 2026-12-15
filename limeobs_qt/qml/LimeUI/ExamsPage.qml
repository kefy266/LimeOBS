import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import LimeBackend

// Sınavlar: tür filtresi, sınav seçerek ortalama (genel + ders bazında), puan grafiği ve sınav detayı.
PageScaffold {
    id: page
    pageName: "exams"
    title: qsTr("Sınavlar")
    subtitle: qsTr("Sınavları seçerek ortalamalarını görebilirsin")

    property string filter: App.odsOnly ? "ods" : "deneme"
    property var selected: ({})
    property var detailExam: null

    // Akbim ODS (yayınevi/kurum denemeleri) ayrı bir sistemden gelir; bağlıysa listeye katılır
    property var odsData: null
    readonly property bool odsLinked: !!(odsData && odsData.linked)
    readonly property bool odsLoading: App.loadingPages.indexOf("ods") >= 0
    readonly property var odsExams: odsData && odsData.exams ? odsData.exams : []
    readonly property var allExams: (ready ? pageData.exams : []).concat(odsExams)
    readonly property var shown: allExams.filter(e => filter === "all" || e.kind === filter)
    readonly property var picked: shown.filter(e => selected[e.id])
    // Sonucu yayınlanmamış ODS sınavları ortalamaya katılmaz
    readonly property var basis: (picked.length > 0 ? picked : shown).filter(e => e.published !== false)

    function loadOds() {
        odsData = App.page("ods") || null
        if (odsData === null) App.refresh("ods")
    }
    Component.onCompleted: if (visible) loadOds()
    Connections {
        target: App
        function onDataChanged(name) { if (name === "ods") page.odsData = App.page("ods") }
        function onOdsChanged() { App.refresh("ods") }
    }
    readonly property var stats: computeStats(basis)

    onVisibleChanged: if (visible) loadOds(); else detailExam = null

    function toggle(id) {
        const s = Object.assign({}, selected)
        if (s[id]) delete s[id]; else s[id] = true
        selected = s
    }
    // Sıfır/eksik değerleri (sıralaması yayınlanmamış sınavlar) saymadan ortalama
    function avgKnown(list, key) {
        const v = list.map(e => Number(e[key] || 0)).filter(x => x > 0)
        return v.length ? v.reduce((t, x) => t + x, 0) / v.length : 0
    }
    function avg(list, key) {
        return list.length ? list.reduce((t, e) => t + Number(e[key] || 0), 0) / list.length : 0
    }
    function computeStats(list) {
        const lessons = {}
        const order = []
        for (const e of list) {
            for (const l of e.lessons) {
                if (!lessons[l.name]) { lessons[l.name] = { name: l.name, n: 0, net: 0, d: 0, y: 0, b: 0, q: 0 }; order.push(l.name) }
                const a = lessons[l.name]
                a.n += 1; a.net += l.net; a.d += l.d; a.y += l.y; a.b += l.b; a.q += l.q
            }
        }
        return {
            count: list.length,
            point: avg(list, "point"), net: avg(list, "net"),
            dogru: avg(list, "dogru"), yanlis: avg(list, "yanlis"), bos: avg(list, "bos"),
            best: list.length ? Math.max(...list.map(e => e.point)) : 0,
            classRank: avgKnown(list, "classRank"), schoolRank: avgKnown(list, "schoolRank"),
            classSize: Math.round(avgKnown(list, "classSize")), schoolSize: Math.round(avgKnown(list, "schoolSize")),
            bestClassRank: Math.min(...list.map(e => e.classRank || Infinity)),
            bestSchoolRank: Math.min(...list.map(e => e.schoolRank || Infinity)),
            lessons: order.map(n => {
                const a = lessons[n]
                return { name: n, count: a.n, net: a.net / a.n, d: a.d / a.n, y: a.y / a.n, b: a.b / a.n,
                         rate: a.q ? 100 * a.d / a.q : 0 }
            })
        }
    }
    function fmt1(v) { return Number(v).toFixed(1).replace(/\.0$/, "").replace(".", ",") }
    function fmt(v) { return Number(v).toFixed(2).replace(/\.?0+$/, "").replace(".", ",") }

    RowLayout {
        Layout.fillWidth: true
        spacing: 10
        Segmented {
            visible: !App.odsOnly
            model: [{ value: "deneme", label: qsTr("Denemeler") }, { value: "tarama", label: qsTr("Taramalar (DAS)") },
                    { value: "ods", label: qsTr("ODS") }, { value: "all", label: qsTr("Tümü") }]
            value: page.filter
            onPicked: v => page.filter = v
        }
        Item { Layout.fillWidth: true }
        OButton {
            visible: page.picked.length > 0
            variant: "ghost"
            text: qsTr("Seçimi temizle")
            onClicked: page.selected = ({})
        }
        OButton {
            visible: page.picked.length < page.shown.length
            variant: "ghost"
            text: qsTr("Tümünü seç")
            onClicked: {
                const s = {}
                for (const e of page.shown) s[e.id] = true
                page.selected = s
            }
        }
    }

    // --- Akbim ODS bağlantısı
    SectionCard {
        visible: page.filter === "ods"
        title: qsTr("Akbim ODS")
        iconName: "chart"
        badge: page.odsLinked ? [page.odsData.school, page.odsData.city].filter(x => x).join(" • ") : ""
        Text {
            Layout.fillWidth: true
            visible: !page.odsLinked
            text: page.odsData && page.odsData.demo
                  ? qsTr("Örnek hesapta ODS bağlanamaz. Kendi hesabınla girince yayınevi ve kurum denemelerini (ör. okul.ozdebir.net) buraya bağlayabilirsin.")
                  : qsTr("Yayınevi ve kurum denemelerinin sonuçları Akbim ODS'te (ör. okul.ozdebir.net) yayınlanır. Bağlarsan net, cevap anahtarı ve Türkiye/il/ilçe/kurum dereceleri burada görünür.")
            wrapMode: Text.WordWrap
            font.family: Theme.font
            font.pixelSize: Theme.fontSmall
            color: Theme.textMuted
        }
        Text {
            Layout.fillWidth: true
            visible: !!(page.odsData && page.odsData.error)
            text: page.odsData && page.odsData.error ? page.odsData.error : ""
            wrapMode: Text.WordWrap
            font.family: Theme.font
            font.pixelSize: Theme.fontSmall
            color: Theme.danger
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 4
            spacing: 10
            Spinner { visible: page.odsLoading }
            Item { Layout.fillWidth: true }
            OButton {
                visible: page.odsLinked
                variant: "ghost"
                text: qsTr("Yenile")
                enabled: !page.odsLoading
                onClicked: App.refresh("ods")
            }
            OButton {
                visible: page.odsLinked && !App.odsOnly
                variant: "ghost"
                text: qsTr("Bağlantıyı kaldır")
                onClicked: App.odsUnlink()
            }
            OButton {
                visible: App.odsOnly
                variant: "ghost"
                text: qsTr("Okul OBS hesabını da bağla")
                onClicked: App.odsJoinObs()
            }
            OButton {
                visible: !page.odsLinked && !(page.odsData && page.odsData.demo)
                variant: "primary"
                text: qsTr("ODS hesabını bağla")
                onClicked: odsDialog.open()
            }
        }
    }

    // --- Ortalamalar
    SectionCard {
        title: page.picked.length > 0 ? qsTr("Seçilen %1 sınavın ortalaması").arg(page.stats.count)
                                      : qsTr("Tüm %1 sınavın ortalaması").arg(page.stats.count)
        iconName: "chart"
        visible: page.stats.count > 0

        GridLayout {
            Layout.fillWidth: true
            columns: 3
            columnSpacing: 12
            rowSpacing: 12
            StatTile {
                label: qsTr("Ortalama puan")
                value: page.fmt(page.stats.point)
                note: page.stats.count > 1 ? qsTr("En yüksek %1").arg(page.fmt(page.stats.best)) : ""
            }
            StatTile { label: qsTr("Ortalama net"); value: page.fmt(page.stats.net) }
            StatTile {
                label: qsTr("Ort. doğru / yanlış / boş")
                value: page.fmt1(page.stats.dogru) + " / " + page.fmt1(page.stats.yanlis) + " / " + page.fmt1(page.stats.bos)
            }
            StatTile {
                label: qsTr("Ort. sınıf sırası")
                value: page.stats.classRank ? page.fmt1(page.stats.classRank) : "–"
                note: !page.stats.classRank ? "" : [
                    page.stats.classSize ? qsTr("%1 öğrenci içinde").arg(page.stats.classSize) : "",
                    page.stats.count > 1 && isFinite(page.stats.bestClassRank) ? qsTr("en iyi %1.").arg(page.stats.bestClassRank) : ""
                ].filter(x => x).join(" • ")
            }
            StatTile {
                label: qsTr("Ort. kurum sırası")
                value: page.stats.schoolRank ? page.fmt1(page.stats.schoolRank) : "–"
                note: !page.stats.schoolRank ? "" : [
                    page.stats.schoolSize ? qsTr("%1 öğrenci içinde").arg(page.stats.schoolSize) : "",
                    page.stats.count > 1 && isFinite(page.stats.bestSchoolRank) ? qsTr("en iyi %1.").arg(page.stats.bestSchoolRank) : ""
                ].filter(x => x).join(" • ")
            }
            StatTile {
                label: qsTr("Sınav sayısı")
                value: String(page.stats.count)
            }
        }

        Text {
            visible: page.stats.lessons.length > 0
            Layout.topMargin: 14
            text: qsTr("Ders bazında ortalama net")
            font.family: Theme.font
            font.pixelSize: Theme.fontSmall
            font.weight: Font.DemiBold
            color: Theme.textMuted
        }
        Repeater {
            model: page.stats.lessons
            delegate: LessonBar {
                required property var modelData
                required property int index
                showDivider: index > 0
                name: modelData.name
                detail: qsTr("D %1 • Y %2 • B %3%4").arg(page.fmt(modelData.d)).arg(page.fmt(modelData.y))
                        .arg(page.fmt(modelData.b))
                        .arg(modelData.count < page.stats.count ? qsTr(" • %1 sınavda").arg(modelData.count) : "")
                value: page.fmt(modelData.net)
                ratio: modelData.rate / 100
            }
        }
        EmptyText {
            visible: page.stats.lessons.length === 0
            Layout.topMargin: 8
            text: qsTr("Bu sınavların ders bazında karnesi henüz yayınlanmamış.")
        }
    }

    SectionCard {
        visible: page.basis.length > 1
        title: qsTr("Puan gelişimi")
        iconName: "chart"
        PointBars {
            Layout.fillWidth: true
            Layout.preferredHeight: 150
            values: page.basis.slice().reverse().map(e => Math.round(e.point))
            labels: page.basis.slice().reverse().map(e => e.date)
        }
    }

    // --- Sınav listesi
    SectionCard {
        title: qsTr("Sınavlar")
        badge: qsTr("Seçmek için kutuya, ayrıntı için satıra tıkla")
        iconName: "list"
        Repeater {
            model: page.shown
            delegate: Item {
                id: examRow
                required property var modelData
                required property int index
                Layout.fillWidth: true
                implicitHeight: rowLayout.implicitHeight + 16

                Rectangle {
                    visible: examRow.index > 0
                    width: parent.width
                    height: 1
                    color: Theme.border
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: if (examRow.modelData.published !== false) page.detailExam = examRow.modelData
                }
                RowLayout {
                    id: rowLayout
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 12
                    OCheckBox {
                        checked: !!page.selected[examRow.modelData.id]
                        onClicked: page.toggle(examRow.modelData.id)
                        Accessible.name: qsTr("%1 sınavını seç").arg(examRow.modelData.name)
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        Text {
                            Layout.fillWidth: true
                            text: examRow.modelData.name
                            elide: Text.ElideRight
                            font.family: Theme.font
                            font.pixelSize: Theme.fontUi
                            color: Theme.text
                        }
                        Text {
                            Layout.fillWidth: true
                            elide: Text.ElideRight
                            text: examRow.modelData.published === false
                                  ? qsTr("%1 • Sonuç henüz yayınlanmamış").arg(examRow.modelData.date)
                                  : qsTr("%1 • Net %2 • D %3 / Y %4 / B %5").arg(examRow.modelData.date)
                                  .arg(page.fmt(examRow.modelData.net)).arg(examRow.modelData.dogru)
                                  .arg(examRow.modelData.yanlis).arg(examRow.modelData.bos)
                                  + (examRow.modelData.kind === "ods" && page.filter !== "ods" ? qsTr(" • ODS") : "")
                            font.family: Theme.font
                            font.pixelSize: Theme.fontSmall
                            color: Theme.textMuted
                        }
                    }
                    Text {
                        visible: examRow.modelData.published !== false
                        text: qsTr("%1 puan").arg(page.fmt(examRow.modelData.point))
                        font.family: Theme.font
                        font.pixelSize: Theme.fontUi
                        font.weight: Font.DemiBold
                        font.features: { "tnum": 1 }
                        color: Theme.text
                    }
                    Icon { name: "chevron-right"; size: 16; color: Theme.textFaint }
                }
            }
        }
        EmptyText {
            visible: page.shown.length === 0
            text: page.filter === "ods" && !page.odsLinked ? qsTr("ODS hesabı bağlı değil.") : qsTr("Bu türde sınav yok.")
        }
    }

    OdsLinkDialog { id: odsDialog }

    ExamDetail {
        exam: page.detailExam
        onClosed: page.detailExam = null
    }
}
