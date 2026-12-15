import QtQuick
import QtQuick.Controls.Basic
import LimeBackend

ApplicationWindow {
    id: window
    signal hiddenToTray()
    width: 1180
    height: 780
    minimumWidth: 760
    minimumHeight: 520
    visible: true
    title: "LimeOBS"
    color: Theme.bg

    // Kayıtlı hesap varsa açılışta giriş ekranı yerine karşılama animasyonu gösterilir;
    // otomatik giriş bitince (ve animasyon en az bir kez görününce) panele ya da giriş ekranına geçilir.
    property bool splash: App.schoolUrl.length > 0
    property bool splashMinDone: false
    Timer { interval: 1300; running: window.splash; onTriggered: window.splashMinDone = true }
    Connections {
        target: App
        function onBusyChanged() { window.endSplashIfDone() }
        function onLoggedInChanged() { window.endSplashIfDone() }
    }
    onSplashMinDoneChanged: endSplashIfDone()
    function endSplashIfDone() {
        if (splash && splashMinDone && !App.busy)
            splash = false
    }

    Component.onCompleted: App.tryAutoLogin()

    // Tepsi açıksa kapatma düğmesi pencereyi gizler (uygulama arka planda bildirim göndermeye devam eder)
    onClosing: close => {
        if (App.trayAvailable && App.trayEnabled && App.loggedIn && !App.odsOnly) {
            close.accepted = false
            window.hide()
            window.hiddenToTray()
        } else {
            Qt.quit()
        }
    }

    Loader {
        id: main
        anchors.fill: parent
        sourceComponent: window.splash ? splashPage : (App.loggedIn ? shell : login)
        // Ekranlar arasında yumuşak geçiş
        onLoaded: { item.opacity = 0; fadeIn.restart() }
        NumberAnimation { id: fadeIn; target: main.item; property: "opacity"; to: 1; duration: 350; easing.type: Easing.OutCubic }
    }

    UpdateBanner {
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 20
        z: 50
    }

    Toast { id: toast }
    // Oynatıcı yalnızca gerektiğinde yüklenir (QtMultimedia yoksa backend dosyayı harici açar)
    Loader { id: media; active: false; source: "MediaViewer.qml" }
    Connections {
        target: App
        function onToast(message) { toast.show(message) }
        function onMediaReady(url, name, audioOnly) {
            media.active = true
            if (media.item) media.item.play(url, name, audioOnly)
            else toast.show(qsTr("Oynatıcı açılamadı."))
        }
    }

    Component { id: splashPage; Splash {} }
    Component { id: login; LoginPage {} }
    Component { id: shell; Shell {} }
}
