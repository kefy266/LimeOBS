import QtQuick

// Kayıtlı hesapla açılışta, otomatik giriş sürerken gösterilen karşılama animasyonu.
Rectangle {
    id: root
    color: Theme.bg

    Item {
        id: center
        anchors.centerIn: parent
        width: 220
        height: 220

        // Logonun arkasında dalga dalga yayılan halkalar
        Repeater {
            model: 2
            delegate: Rectangle {
                id: ring
                required property int index
                anchors.centerIn: parent
                width: 104
                height: 104
                radius: width / 2
                color: "transparent"
                border.width: 2
                border.color: Theme.accent
                opacity: 0
                scale: 1
                SequentialAnimation {
                    running: root.visible
                    loops: Animation.Infinite
                    PauseAnimation { duration: 500 + ring.index * 800 }
                    ParallelAnimation {
                        NumberAnimation { target: ring; property: "scale"; from: 1; to: 2; duration: 1600; easing.type: Easing.OutCubic }
                        NumberAnimation { target: ring; property: "opacity"; from: 0.45; to: 0; duration: 1600; easing.type: Easing.OutCubic }
                    }
                }
            }
        }

        Rectangle {
            anchors.centerIn: parent
            width: 104
            height: 104
            radius: width / 2
            color: Theme.accentSoft
            scale: logo.scale
            opacity: logo.opacity
        }

        Image {
            id: logo
            anchors.centerIn: parent
            width: 72
            height: 72
            source: "logo.png"
            sourceSize: Qt.size(144, 144)
            smooth: true
            mipmap: true
            opacity: 0
            scale: 0.5
        }
    }

    Column {
        id: caption
        anchors.top: center.bottom
        anchors.topMargin: -36
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 6
        opacity: 0

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "LimeOBS"
            font.family: Theme.font
            font.pixelSize: 26
            font.weight: Font.Bold
            color: Theme.text
        }
        Text {
            id: status
            property int dots: 0
            anchors.horizontalCenter: parent.horizontalCenter
            text: qsTr("Giriş yapılıyor") + ".".repeat(dots) + " ".repeat(3 - dots)
            font.family: Theme.font
            font.pixelSize: Theme.fontSmall
            color: Theme.textMuted
            Timer {
                interval: 400
                repeat: true
                running: root.visible
                onTriggered: status.dots = (status.dots + 1) % 4
            }
        }
    }

    // Giriş: logo büyüyerek belirir, sonra yazı aşağıdan kayarak gelir; logo hafifçe dönmeye devam eder
    SequentialAnimation {
        running: true
        ParallelAnimation {
            NumberAnimation { target: logo; property: "opacity"; to: 1; duration: 450; easing.type: Easing.OutCubic }
            NumberAnimation { target: logo; property: "scale"; to: 1; duration: 650; easing.type: Easing.OutBack; easing.overshoot: 2.2 }
        }
        ParallelAnimation {
            NumberAnimation { target: caption; property: "opacity"; to: 1; duration: 400; easing.type: Easing.OutCubic }
            NumberAnimation { target: caption; property: "anchors.topMargin"; from: -36; to: -20; duration: 400; easing.type: Easing.OutCubic }
        }
    }
    RotationAnimation {
        target: logo
        running: root.visible
        from: 0
        to: 360
        duration: 6000
        loops: Animation.Infinite
    }
}
