import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import LimeBackend

Rectangle {
    id: root
    color: Theme.bg
    property string error: ""

    Connections {
        target: App
        function onLoginFailed(message) { root.error = message }
    }

    // İlk odak yalnızca açılışta verilir: okul adresi kayıtlıysa T.C. alanı, değilse okul alanı.
    // (Bağlama olarak yazılırsa okul alanına yazılan ilk harfte odak T.C. alanına kaçıyordu.)
    Component.onCompleted: (App.schoolUrl.length > 0 ? tc : school).forceActiveFocus()

    component Field: TextField {
        id: field
        Layout.fillWidth: true
        implicitHeight: 44
        leftPadding: 14
        font.family: Theme.font
        font.pixelSize: Theme.fontBody
        color: Theme.text
        placeholderTextColor: Theme.textFaint
        selectionColor: Theme.accentSoft
        enabled: !App.busy
        background: Rectangle {
            radius: Theme.radius
            color: Theme.surface
            border.width: 1
            border.color: field.activeFocus ? Theme.accent : Theme.border
        }
    }

    ColumnLayout {
        anchors.centerIn: parent
        width: Math.min(380, parent.width - 48)
        spacing: 14

        Image {
            Layout.alignment: Qt.AlignHCenter
            source: "logo.png"
            sourceSize: Qt.size(64, 64)
            Layout.preferredWidth: 64
            Layout.preferredHeight: 64
            Accessible.ignored: true
        }
        Text {
            Layout.alignment: Qt.AlignHCenter
            text: qsTr("LimeOBS'a hoş geldin")
            font.family: Theme.font
            font.pixelSize: Theme.fontHeading + 4
            font.weight: Font.DemiBold
            color: Theme.text
        }
        Text {
            Layout.alignment: Qt.AlignHCenter
            Layout.bottomMargin: 10
            text: qsTr("Okulunun OBS bilgileriyle giriş yap")
            font.family: Theme.font
            font.pixelSize: Theme.fontUi
            color: Theme.textMuted
        }

        // Akbim OBS kullanan herhangi bir okul: tarayıcıda OBS'e girilen adres
        Field {
            id: school
            text: App.schoolUrl
            placeholderText: qsTr("Okulunun OBS adresi (ör. okuladiobs.com)")
            inputMethodHints: Qt.ImhUrlCharactersOnly
            onAccepted: tc.forceActiveFocus()
        }
        Field {
            id: tc
            placeholderText: qsTr("T.C. kimlik numarası")
            inputMethodHints: Qt.ImhDigitsOnly
            maximumLength: 11
            onAccepted: password.forceActiveFocus()
        }
        Field {
            id: password
            placeholderText: qsTr("Şifre")
            echoMode: TextInput.Password
            onAccepted: if (loginBtn.enabled) loginBtn.clicked()
        }
        OCheckBox {
            id: remember
            checked: true
            enabled: !App.busy
            text: qsTr("Beni hatırla")
            font.family: Theme.font
            font.pixelSize: Theme.fontUi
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
        OButton {
            id: loginBtn
            Layout.fillWidth: true
            implicitHeight: 44
            variant: "primary"
            text: App.busy ? qsTr("Giriş yapılıyor…") : qsTr("Giriş yap")
            enabled: !App.busy && school.text.trim().length > 3 && tc.text.length > 0 && password.text.length > 0
            onClicked: { root.error = ""; App.login(school.text, tc.text, password.text, remember.checked) }
        }
        // Telefonda giriş yapılmış LimeOBS ile QR okutarak giriş
        OButton {
            Layout.fillWidth: true
            implicitHeight: 44
            text: qsTr("Telefonla giriş yap (QR kod)")
            iconName: "smartphone"
            visible: !App.busy
            onClicked: { root.error = ""; App.startQrLogin(); qrPopup.open() }
        }
        // Akbim ODS (yayınevi/kurum denemeleri): OBS hesabı olmadan yalnızca sınav sonuçları
        OButton {
            Layout.fillWidth: true
            implicitHeight: 44
            text: qsTr("Akbim ODS ile giriş yap")
            iconName: "chart"
            visible: !App.busy && !App.odsSaved
            onClicked: { root.error = ""; odsDialog.open() }
            ToolTip.visible: hovered
            ToolTip.delay: 500
            ToolTip.text: qsTr("OBS hesabın yoksa yayınevi ve kurum denemelerini (ör. okul.ozdebir.net) tek başına görebilirsin.")
        }
        OButton {
            Layout.fillWidth: true
            implicitHeight: 44
            text: qsTr("ODS hesabınla devam et")
            iconName: "chart"
            visible: !App.busy && App.odsSaved
            onClicked: App.odsResume()
        }
        Text {
            visible: App.odsSaved && !App.busy
            Layout.fillWidth: true
            text: qsTr("OBS'e giriş yaparsan ODS sınavların da OBS hesabına bağlanır.")
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            font.family: Theme.font
            font.pixelSize: Theme.fontSmall
            color: Theme.textFaint
        }
        // Okul hesabı olmayanlar için uydurma verilerle örnek hesap
        Text {
            id: demoLink
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: 4
            text: qsTr("Hesabın yok mu? <b>Örnek hesapla dene</b>")
            textFormat: Text.StyledText
            font.family: Theme.font
            font.pixelSize: Theme.fontSmall
            color: demoArea.containsMouse ? Theme.accent : Theme.textMuted
            visible: !App.busy
            MouseArea {
                id: demoArea
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: { root.error = ""; App.startDemo() }
            }
        }
    }

    OdsLinkDialog { id: odsDialog; signIn: true }

    // Telefondan QR ile giriş: telefon QR'ı okuyup giriş bilgilerini şifreli olarak gönderir
    Popup {
        id: qrPopup
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(420, parent ? parent.width - 48 : 420)
        modal: true
        padding: 24
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        onClosed: if (App.qrState === "bekliyor") App.cancelQrLogin()
        background: Rectangle {
            radius: Theme.radiusLg
            color: Theme.elevated
            border.width: 1
            border.color: Theme.border
        }

        Connections {
            target: App
            function onQrChanged() { if (App.qrState === "alindi") qrPopup.close() }
        }

        contentItem: ColumnLayout {
            spacing: 14
            Text {
                Layout.fillWidth: true
                text: qsTr("Telefonla giriş yap")
                font.family: Theme.font
                font.pixelSize: Theme.fontTitle
                font.weight: Font.DemiBold
                color: Theme.text
            }
            Text {
                Layout.fillWidth: true
                text: qsTr("Telefonundaki LimeOBS'ta Profil → <b>Bilgisayarda giriş yap</b>'a dokun ve bu kodu okut.")
                textFormat: Text.StyledText
                wrapMode: Text.WordWrap
                font.family: Theme.font
                font.pixelSize: Theme.fontUi
                color: Theme.textMuted
            }
            Rectangle {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 248
                Layout.preferredHeight: 248
                radius: Theme.radius
                color: "#ffffff"
                visible: App.qrState === "bekliyor"
                Image {
                    anchors.fill: parent
                    anchors.margins: 8
                    source: App.qrCode
                    sourceSize: Qt.size(464, 464)
                    smooth: false
                    fillMode: Image.PreserveAspectFit
                    Accessible.name: qsTr("Giriş QR kodu")
                }
            }
            Text {
                Layout.fillWidth: true
                visible: App.qrState === "bekliyor"
                text: qsTr("Telefonun bekleniyor… Kod 5 dakika geçerli. Giriş bilgilerin uçtan uca şifreli gelir.")
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                font.family: Theme.font
                font.pixelSize: Theme.fontSmall
                color: Theme.textFaint
            }
            Text {
                Layout.fillWidth: true
                visible: App.qrMessage.length > 0
                text: App.qrMessage
                wrapMode: Text.WordWrap
                font.family: Theme.font
                font.pixelSize: Theme.fontUi
                color: Theme.danger
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Item { Layout.fillWidth: true }
                OButton {
                    visible: App.qrState === "suresi-doldu" || App.qrState === "hata"
                    variant: "primary"
                    text: qsTr("Yeni kod oluştur")
                    onClicked: App.startQrLogin()
                }
                OButton {
                    text: qsTr("Kapat")
                    onClicked: qrPopup.close()
                }
            }
        }
    }
}
