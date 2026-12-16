import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import LimeBackend

// Akbim ODS hesabı bağlama: ODS adresi → il → kurum (aramalı liste) → sınıf seviyesi → öğrenci no / T.C.
Popup {
    id: root
    parent: Overlay.overlay
    anchors.centerIn: parent
    width: Math.min(520, parent ? parent.width - 48 : 520)
    height: Math.min(contentItem.implicitHeight + 48, parent ? parent.height - 48 : 640)
    modal: true
    padding: 24
    closePolicy: Popup.CloseOnEscape

    // signIn: giriş ekranından, OBS hesabı olmadan yalnızca ODS ile giriş
    property bool signIn: false
    property string url: "okul.ozdebir.net"
    property string city: ""
    property string kurum: ""
    property string kurumName: ""
    property string level: ""
    property string error: ""
    property bool working: false

    // App.page() bir yuvadır, değişince bağlama kendiliğinden yenilenmez: veri gelince elle atanır
    property var cities: []
    property var schools: []
    readonly property var shownSchools: {
        const q = schoolSearch.text.trim().toLocaleLowerCase(Qt.locale("tr_TR"))
        const list = q ? schools.filter(s => s.label.toLocaleLowerCase(Qt.locale("tr_TR")).indexOf(q) >= 0) : schools
        return list.slice(0, 200)
    }
    readonly property bool loadingCities: App.loadingPages.indexOf("ods_cities") >= 0
    readonly property bool loadingSchools: App.loadingPages.indexOf("ods_schools") >= 0

    onOpened: {
        error = ""; working = false; city = ""; kurum = ""; kurumName = ""; level = ""; schools = []; cities = []
        number.text = ""; schoolSearch.text = ""
        App.odsLoadCities(url)
    }

    Connections {
        target: App
        function onDataChanged(name) {
            if (name === "ods_schools") {
                const d = App.page("ods_schools") || {}
                if (d.city === root.city) root.schools = d.items || []
            }
            if (name === "ods_cities") {
                const d = App.page("ods_cities") || {}
                root.cities = d.items || []
                if (d.error) root.error = qsTr("ODS adresine ulaşılamadı. Adresi kontrol et.")
            }
        }
        function onOdsLinkFinished(ok, message) {
            root.working = false
            if (ok) root.close(); else root.error = message
        }
    }

    background: Rectangle {
        radius: Theme.radiusLg
        color: Theme.elevated
        border.width: 1
        border.color: Theme.border
    }

    component Label2: Text {
        font.family: Theme.font
        font.pixelSize: Theme.fontSmall
        font.weight: Font.DemiBold
        color: Theme.textMuted
    }
    component Field: TextField {
        id: f
        Layout.fillWidth: true
        implicitHeight: 40
        leftPadding: 12
        font.family: Theme.font
        font.pixelSize: Theme.fontUi
        color: Theme.text
        placeholderTextColor: Theme.textFaint
        selectionColor: Theme.accentSoft
        enabled: !root.working
        background: Rectangle {
            radius: Theme.radius
            color: Theme.surface
            border.width: 1
            border.color: f.activeFocus ? Theme.accent : Theme.border
        }
    }
    component Choice: ComboBox {
        id: c
        Layout.fillWidth: true
        implicitHeight: 40
        textRole: "label"
        valueRole: "value"
        font.family: Theme.font
        font.pixelSize: Theme.fontUi
        enabled: !root.working && count > 0
        contentItem: Text {
            leftPadding: 12
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
            text: c.currentIndex >= 0 ? c.displayText : c.placeholder
            font: c.font
            color: c.currentIndex >= 0 ? Theme.text : Theme.textFaint
        }
        property string placeholder
        background: Rectangle {
            radius: Theme.radius
            color: Theme.surface
            border.width: 1
            border.color: c.activeFocus ? Theme.accent : Theme.border
        }
        delegate: ItemDelegate {
            required property var modelData
            required property int index
            width: ListView.view.width
            highlighted: c.highlightedIndex === index
            contentItem: Text {
                text: modelData.label
                font: c.font
                color: Theme.text
                elide: Text.ElideRight
            }
            background: Rectangle { color: parent.highlighted ? Theme.hover : "transparent" }
        }
        popup.background: Rectangle {
            radius: Theme.radius
            color: Theme.elevated
            border.width: 1
            border.color: Theme.border
        }
    }

    contentItem: ColumnLayout {
        spacing: 10
        RowLayout {
            Layout.fillWidth: true
            Text {
                Layout.fillWidth: true
                text: root.signIn ? qsTr("Akbim ODS ile giriş yap") : qsTr("ODS hesabını bağla")
                font.family: Theme.font
                font.pixelSize: Theme.fontTitle
                font.weight: Font.DemiBold
                color: Theme.text
            }
            IconButton { iconName: "x"; tip: qsTr("Kapat"); onClicked: root.close() }
        }
        Text {
            Layout.fillWidth: true
            text: qsTr("Akbim ODS (Online Değerlendirme Sistemi) yayınevi ve kurum denemelerinin sonuçlarını gösterir. "
                       + "Bilgiler yalnızca bu bilgisayarda, numaran şifrelenerek saklanır.")
            wrapMode: Text.WordWrap
            font.family: Theme.font
            font.pixelSize: Theme.fontSmall
            color: Theme.textMuted
        }

        Label2 { text: qsTr("ODS adresi") }
        RowLayout {
            Layout.fillWidth: true
            Field {
                id: urlField
                text: root.url
                placeholderText: "okul.ozdebir.net"
                inputMethodHints: Qt.ImhUrlCharactersOnly
                onEditingFinished: if (text.trim() && text.trim() !== root.url) { root.url = text.trim(); App.odsLoadCities(root.url) }
            }
            Spinner { visible: root.loadingCities; Layout.preferredWidth: 20; Layout.preferredHeight: 20 }
        }

        Label2 { text: qsTr("İl") }
        Choice {
            id: cityBox
            model: root.cities
            placeholder: root.loadingCities ? qsTr("Yükleniyor…") : qsTr("İl seç")
            currentIndex: -1
            onActivated: {
                root.city = currentValue; root.kurum = ""; root.kurumName = ""; root.schools = []
                schoolSearch.text = ""
                App.odsLoadSchools(root.url, root.city)
            }
        }

        Label2 { text: qsTr("Kurum") }
        Field {
            id: schoolSearch
            enabled: !root.working && root.city.length > 0
            placeholderText: root.loadingSchools ? qsTr("Kurumlar yükleniyor…")
                             : root.kurumName ? root.kurumName : qsTr("Okulunun adını yaz ve listeden seç")
        }
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(180, schoolList.contentHeight + 2)
            visible: root.city.length > 0 && schoolSearch.text.trim().length > 0 && root.shownSchools.length > 0
            radius: Theme.radius
            color: Theme.surface
            border.width: 1
            border.color: Theme.border
            clip: true
            ListView {
                id: schoolList
                anchors.fill: parent
                anchors.margins: 1
                model: root.shownSchools
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar {}
                delegate: ItemDelegate {
                    required property var modelData
                    width: ListView.view.width
                    contentItem: Text {
                        text: modelData.label
                        wrapMode: Text.WordWrap
                        font.family: Theme.font
                        font.pixelSize: Theme.fontSmall
                        color: Theme.text
                    }
                    background: Rectangle { color: parent.hovered ? Theme.hover : "transparent" }
                    onClicked: { root.kurum = modelData.value; root.kurumName = modelData.label; schoolSearch.text = "" }
                }
            }
        }
        Text {
            visible: root.kurumName.length > 0
            Layout.fillWidth: true
            text: qsTr("Seçilen: <b>%1</b>").arg(root.kurumName)
            textFormat: Text.StyledText
            wrapMode: Text.WordWrap
            font.family: Theme.font
            font.pixelSize: Theme.fontSmall
            color: Theme.accent
        }

        Label2 { text: qsTr("Sınıf seviyesi") }
        Choice {
            id: levelBox
            model: [4, 5, 6, 7, 8, 9, 10, 11, 12].map(n => ({ value: String(n), label: n === 12 ? qsTr("12. sınıf / mezun") : qsTr("%1. sınıf").arg(n) }))
            placeholder: qsTr("Seviye seç")
            currentIndex: -1
            onActivated: root.level = currentValue
        }

        Label2 { text: qsTr("Öğrenci no veya T.C. kimlik no") }
        Field {
            id: number
            placeholderText: qsTr("ODS'e girerken yazdığın numara")
            inputMethodHints: Qt.ImhDigitsOnly
            onAccepted: if (linkBtn.enabled) linkBtn.clicked()
        }

        Text {
            visible: root.error.length > 0
            Layout.fillWidth: true
            text: root.error
            wrapMode: Text.WordWrap
            font.family: Theme.font
            font.pixelSize: Theme.fontSmall
            color: Theme.danger
        }
        RowLayout {
            Layout.fillWidth: true
            Layout.topMargin: 4
            Item { Layout.fillWidth: true }
            OButton { text: qsTr("Vazgeç"); onClicked: root.close() }
            OButton {
                id: linkBtn
                variant: "primary"
                text: root.working ? qsTr("Bağlanıyor…") : root.signIn ? qsTr("Giriş yap") : qsTr("Bağla")
                enabled: !root.working && root.city && root.kurum && root.level && number.text.trim().length > 0
                onClicked: {
                    root.error = ""; root.working = true
                    App.odsLink(root.url, root.city, root.kurum, root.kurumName, root.level, number.text.trim(), root.signIn)
                }
            }
        }
    }
}
