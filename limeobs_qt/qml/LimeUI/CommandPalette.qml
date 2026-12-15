import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import LimeBackend

Dialog {
    id: root
    signal navigate(string page)
    modal: true
    focus: true
    padding: 0
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
    width: Math.min(620, (parent ? parent.width : 700) - 48)
    height: Math.min(520, (parent ? parent.height : 600) - 64)
    anchors.centerIn: parent

    readonly property var commands: [
        { page: "home", icon: "home", title: qsTr("Ana Sayfa"), detail: qsTr("Günün akışı ve canlı ders") },
        { page: "assistant", icon: "sparkle", title: qsTr("Asistan"), detail: qsTr("OBS verilerin hakkında soru sor") },
        { page: "schedule", icon: "calendar", title: qsTr("Ders Programı"), detail: qsTr("Haftalık program ve PDF") },
        { page: "homework", icon: "book", title: qsTr("Ödevler"), detail: qsTr("Aktif ödevler ve ek dosyalar") },
        { page: "exams", icon: "chart", title: qsTr("Deneme Sınavları"), detail: qsTr("Sonuçlar, karne ve gelişim") },
        { page: "classical", icon: "pencil", title: qsTr("Yazılı Sınavlar"), detail: qsTr("Dönemlik yazılı notları") },
        { page: "attendance", icon: "check", title: qsTr("Devamsızlık"), detail: qsTr("Yoklama ve katılım bilgileri") },
        { page: "etut", icon: "clock", title: qsTr("Etüt ve Birebir"), detail: qsTr("Etüt programı ve randevular") },
        { page: "food", icon: "food", title: qsTr("Yemek Listesi"), detail: qsTr("Günlük ve aylık menü") },
        { page: "messages", icon: "mail", title: qsTr("Gelen Kutusu"), detail: qsTr("Mesajları oku ve yanıtla") },
        { page: "library", icon: "list", title: qsTr("Kütüphane"), detail: qsTr("Kitaplar ve katalog arama") },
        { page: "announcements", icon: "info", title: qsTr("Duyuru ve Etkinlikler"), detail: qsTr("Okul bildirimleri") },
        { page: "teachers", icon: "user", title: qsTr("Öğretmenlerim"), detail: qsTr("Öğretmen listesi ve iletişim") },
        { page: "profile", icon: "user", title: qsTr("Profil ve Ayarlar"), detail: qsTr("Hesap, tema ve bildirimler") }
    ]
    readonly property var available: App.odsOnly ? commands.filter(c => c.page === "exams") : commands
    property var results: available

    function refresh() {
        const q = search.text.trim().toLocaleLowerCase()
        results = !q ? available : available.filter(c =>
            (c.title + " " + c.detail + " " + c.page).toLocaleLowerCase().indexOf(q) >= 0)
        resultList.currentIndex = results.length ? 0 : -1
    }
    function run(index) {
        if (index < 0 || index >= results.length)
            return
        const page = results[index].page
        close()
        navigate(page)
    }
    function show() {
        open()
    }
    onOpened: {
        search.text = ""
        refresh()
        search.forceActiveFocus()
    }

    background: Rectangle {
        radius: Theme.radiusLg
        color: Theme.elevated
        border.width: 1
        border.color: Theme.borderStrong
    }

    contentItem: ColumnLayout {
        spacing: 0

        RowLayout {
            Layout.fillWidth: true
            Layout.margins: 16
            spacing: 10
            Icon { name: "search"; size: 20; color: Theme.textMuted }
            TextField {
                id: search
                Layout.fillWidth: true
                placeholderText: qsTr("Sayfa veya özellik ara…")
                font.family: Theme.font
                font.pixelSize: Theme.fontBody
                color: Theme.text
                selectByMouse: true
                onTextChanged: root.refresh()
                Keys.onDownPressed: resultList.currentIndex = Math.min(resultList.count - 1, resultList.currentIndex + 1)
                Keys.onUpPressed: resultList.currentIndex = Math.max(0, resultList.currentIndex - 1)
                Keys.onReturnPressed: root.run(resultList.currentIndex)
                Keys.onEnterPressed: root.run(resultList.currentIndex)
                background: Rectangle { color: "transparent" }
            }
            Rectangle {
                Layout.preferredWidth: escLabel.implicitWidth + 14
                Layout.preferredHeight: 24
                radius: 6
                color: Theme.surfaceAlt
                border.width: 1
                border.color: Theme.border
                Text {
                    id: escLabel
                    anchors.centerIn: parent
                    text: "ESC"
                    font.family: Theme.font
                    font.pixelSize: Theme.fontCaption
                    color: Theme.textFaint
                }
            }
        }

        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.border }

        ListView {
            id: resultList
            Layout.fillWidth: true
            Layout.fillHeight: true
            Layout.margins: 8
            clip: true
            spacing: 2
            model: root.results
            currentIndex: count ? 0 : -1
            delegate: AbstractButton {
                id: command
                required property var modelData
                required property int index
                width: resultList.width
                height: 58
                hoverEnabled: true
                onHoveredChanged: if (hovered) resultList.currentIndex = index
                onClicked: root.run(index)
                background: Rectangle {
                    radius: Theme.radiusSm
                    color: command.hovered || resultList.currentIndex === command.index ? Theme.hover : "transparent"
                }
                contentItem: RowLayout {
                    spacing: 12
                    Item {
                        Layout.leftMargin: 10
                        Layout.preferredWidth: 24
                        Layout.preferredHeight: 24
                        Icon {
                            anchors.centerIn: parent
                            name: command.modelData.icon
                            size: 19
                            color: resultList.currentIndex === command.index ? Theme.accent : Theme.textMuted
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        Text {
                            Layout.fillWidth: true
                            text: command.modelData.title
                            font.family: Theme.font
                            font.pixelSize: Theme.fontUi
                            font.weight: Font.Medium
                            color: Theme.text
                            horizontalAlignment: Text.AlignLeft
                        }
                        Text {
                            Layout.fillWidth: true
                            text: command.modelData.detail
                            font.family: Theme.font
                            font.pixelSize: Theme.fontCaption
                            color: Theme.textMuted
                            horizontalAlignment: Text.AlignLeft
                        }
                    }
                    Text {
                        Layout.rightMargin: 10
                        Layout.preferredWidth: 24
                        text: "↵"
                        font.family: Theme.font
                        color: Theme.textFaint
                        horizontalAlignment: Text.AlignHCenter
                    }
                }
            }
            Text {
                anchors.centerIn: parent
                visible: resultList.count === 0
                text: qsTr("Sonuç bulunamadı")
                font.family: Theme.font
                color: Theme.textMuted
            }
        }

        Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: Theme.border }
        Text {
            Layout.leftMargin: 16
            Layout.rightMargin: 16
            Layout.topMargin: 10
            Layout.bottomMargin: 10
            text: qsTr("↑ / ↓  seç   •   Enter  aç   •   Ctrl+K  paleti aç/kapat")
            font.family: Theme.font
            font.pixelSize: Theme.fontCaption
            color: Theme.textFaint
        }
    }
}
