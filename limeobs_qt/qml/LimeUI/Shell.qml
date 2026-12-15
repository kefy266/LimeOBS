import QtQuick
import QtQuick.Layouts
import LimeBackend

// Giriş sonrası ana düzen: kenar çubuğu + sayfalar.
RowLayout {
    id: root
    spacing: 0
    // Yalnız-ODS girişinde (OBS hesabı yok) yalnızca sınavlar sayfası vardır
    property string current: "home"
    Component.onCompleted: if (App.odsOnly) current = "exams"
    property bool sidebarOpen: true
    readonly property var pages: ["home", "assistant", "schedule", "homework", "exams", "food", "messages", "profile",
                                  "etut", "attendance", "classical", "library", "announcements", "teachers"]
    function togglePalette() {
        if (commandPalette.opened) commandPalette.close()
        else commandPalette.show()
    }

    Shortcut { sequence: "Ctrl+K"; enabled: root.visible; onActivated: root.togglePalette() }
    Shortcut { sequence: "Meta+K"; enabled: root.visible; onActivated: root.togglePalette() }
    CommandPalette {
        id: commandPalette
        onNavigate: page => root.current = page
    }

    Sidebar {
        visible: root.sidebarOpen
        Layout.preferredWidth: Theme.sidebarWidth
        Layout.fillHeight: true
        current: root.current
        onNavigate: page => root.current = page
        onCollapse: root.sidebarOpen = false
        onPaletteRequested: root.togglePalette()
    }

    Rectangle {
        Layout.fillWidth: true
        Layout.fillHeight: true
        color: Theme.bg

        StackLayout {
            anchors.fill: parent
            currentIndex: root.pages.indexOf(root.current)
            HomePage { onNavigate: page => root.current = page }
            AssistantPage {}
            SchedulePage {}
            HomeworkPage {}
            ExamsPage {}
            FoodPage {}
            MessagesPage {}
            ProfilePage {}
            EtutPage {}
            AttendancePage {}
            ClassicalPage {}
            LibraryPage {}
            AnnouncementsPage {}
            TeachersPage {}
        }

        IconButton {
            visible: !root.sidebarOpen
            x: 10
            y: 10
            iconName: "sidebar"
            tip: qsTr("Kenar çubuğunu göster")
            onClicked: root.sidebarOpen = true
        }
    }
}
