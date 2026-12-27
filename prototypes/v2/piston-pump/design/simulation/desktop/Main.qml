pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

ApplicationWindow {
    id: win
    required property var studio
    required property var shop
    readonly property bool making: view===6
    readonly property var work: shop.state
    readonly property var rec: studio.record
    readonly property bool busy: !!rec.busy
    readonly property var draft: studio.design.state
    readonly property bool pending: !!rec["case"] && draft.dirty
    readonly property bool verified: !!rec.fine && !pending
    onPendingChanged: if (pending && view<3) view=4
    readonly property bool narrow: width<1520
    property int view: 0
    width: Math.max(1080,Math.min(1440, Screen.desktopAvailableWidth))
    height: Math.max(720,Math.min(920, Screen.desktopAvailableHeight-55))
    minimumWidth: 1080; minimumHeight: 720
    visible: true
    color: "#EDF2F6"
    title: making ? "PEAR V2  ·  Manufacturing" : "PEAR V2  ·  Pump motion"
    font.family: Qt.fontFamilies().includes("Inter") ? "Inter" : "DejaVu Sans"
    font.pixelSize: 14
    palette.window: "#FFFFFF"
    palette.windowText: "#143348"
    palette.buttonText: "#143348"
    palette.button: "#EFF4F7"
    palette.text: "#143348"
    palette.base: "#FFFFFF"
    palette.highlight: "#00796D"
    palette.highlightedText: "white"
    onClosing: close => {
        close.accepted = !busy && !work.busy && !pending && !work.dirty
        if (!busy && !work.busy && (pending || work.dirty)) leave.open()
    }
    Dialog {
        id: leave
        anchors.centerIn: parent; modal: true
        title: win.work.dirty ? "Discard unsaved plans and any pump edits?" : "Discard unapplied changes?"
        standardButtons: Dialog.Discard | Dialog.Cancel
        onDiscarded: { if (win.pending) win.studio.design.discard(); win.shop.abandon(); win.close() }
    }
    Shortcut { sequence: "Ctrl+1"; enabled: !win.pending && !win.busy; onActivated: win.view=0 }
    Shortcut { sequence: "Ctrl+2"; enabled: !!win.rec["case"]; onActivated: win.view=3 }
    Shortcut { sequence: "Ctrl+3"; enabled: !!win.rec["case"]; onActivated: win.view=4 }
    Shortcut { sequence: "Ctrl+4"; enabled: win.verified; onActivated: win.view=1 }
    Shortcut { sequence: "Ctrl+5"; enabled: win.verified; onActivated: win.view=2 }


    Shortcut { sequence: "Ctrl+6"; enabled: !!win.rec["case"]; onActivated: win.view=5 }

    Shortcut { sequence: "Ctrl+7"; onActivated: win.view=6 }

    FileDialog {
        id: pick
        title: "Open Study 30 motion case"
        nameFilters: ["Motion case (*.json)", "All files (*)"]
        onAccepted: win.studio.openCase(selectedFile)
    }
    FolderDialog {
        id: folder
        title: "Select the run folder containing manifest.json"
        onAccepted: win.studio.openRun(selectedFolder)
    }
    component Tool: Button {
        id: ctl
        property bool strong: false
        property string glyph: ""
        property bool flatStyle: false
        implicitHeight: flatStyle ? 29 : 37
        implicitWidth: Math.ceil(contentItem.implicitWidth)+(flatStyle ? 10 : 24)
        font.pixelSize: 13; font.weight: Font.DemiBold
        enabled: !win.busy
        contentItem: Row {
            spacing: 7
            Glyph {
                visible: !!ctl.glyph; name: ctl.glyph; ink: word.color
                width: 17; height: 17; anchors.verticalCenter: parent.verticalCenter
            }
            Text {
                id: word; font: ctl.font; text: ctl.text; anchors.verticalCenter: parent.verticalCenter
                color: ctl.strong ? "white" : (!ctl.enabled ? "#82919B" : (ctl.flatStyle ? "#007267" : "#1D394C"))
            }
        }
        leftPadding: flatStyle ? 5 : 12
        rightPadding: leftPadding
        background: Rectangle {
            radius: 7
            color: ctl.strong ? (!ctl.enabled ? "#96B3B6" : (ctl.hovered ? "#005F56" : "#00796D"))
                  : (ctl.hovered ? "#E5F1F0" : (ctl.flatStyle ? "transparent" : "#FFFFFF"))
            border.color: ctl.visualFocus ? "#19A692" : (ctl.strong || ctl.flatStyle ? "transparent" : "#CCD8DF")
            border.width: ctl.visualFocus ? 2 : 1
        }
    }
    header: Rectangle {
        height: 62; color: "white"
        Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: "#D6E2E7" }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 19; anchors.rightMargin: 19; spacing: 9
            Rectangle {
                width: 34; height: 34; radius: 8; color: "#007D74"
                Glyph { name: "cycle"; ink: "white"; width: 26; height: 26; anchors.centerIn: parent }
            }
            Label { text: "PEAR"; font.pixelSize: 21; font.bold: true; color: "#112F40"; font.letterSpacing: 0.5 }
            Rectangle { visible: !win.narrow; width: 1; height: 21; color: "#CFDCE2"; Layout.leftMargin: 5; Layout.rightMargin: 5 }
            Label { visible: !win.narrow; text: "Piston pump"; color: "#18374B"; font.pixelSize: 15; font.weight: Font.DemiBold }
            Rectangle {
                width: 32; height: 22; color: "#EAF1F5"; radius: 5
                Label { anchors.centerIn: parent; text: "V2"; color: "#46677B"; font.pixelSize: 12; font.bold: true }
            }
            Item { Layout.fillWidth: true }
            Repeater {
                model: ["Cycle","Assembly","Drive","Manufacture","Sheet","Plots","Results"]
                Button {
                    id: tab
                    required property int index
                    required property string modelData
                    readonly property int page: [0,3,5,6,4,1,2][index]
                    readonly property bool active: win.view===page
                    readonly property color ink: !enabled ? "#899BA8" : active ? "#00746B" : "#3F6074"
                    enabled: page===6 || !!win.rec["case"] && (page>=3 || (page===0 && !win.pending) || win.verified)
                    Layout.fillHeight: true; implicitWidth: Math.ceil(tabLabel.implicitWidth)+(win.width<1290 ? 11 : win.narrow ? 36 : 48)
                    text: modelData; objectName: "view"+page
                    Accessible.checkable: true; Accessible.checked: active
                    onClicked: win.view=page
                    contentItem: Item {
                        Row {
                            spacing: 7; anchors.centerIn: parent
                            Glyph { visible: win.width>=1290; name: ["cycle","assembly","drive","manufacture","sheet","plots","summary"][tab.index]; ink: tab.ink; width: 18; height: 18 }
                            Label {
                                id: tabLabel; text: tab.text; color: tab.ink; font.pixelSize: 14
                                font.weight: tab.active ? Font.Bold : Font.Medium
                            }
                        }
                    }
                    background: Rectangle {
                        color: tab.hovered || tab.visualFocus ? "#F3F8FA" : "transparent"
                        Rectangle { visible: tab.active; width: parent.width; height: 3; radius: 1; anchors.bottom: parent.bottom; color: "#007E75" }
                    }
                }
            }
            Item { Layout.fillWidth: true }
            Tool {
                visible: win.making; text: "Import STEP"; glyph: win.narrow ? "" : "open"
                enabled: !win.work.busy && win.shop.available; onClicked: shopPage.browse()
            }
            Tool {
                visible: win.making; text: "Use pump"; objectName: "usePump"
                enabled: !win.work.busy && !!win.draft.key && !win.draft.error && !win.busy && win.shop.available
                onClicked: shopPage.replace("pump","")
            }
            Tool {
                visible: win.making; text: "Save plan"; objectName: "savePlan"; strong: true
                enabled: !win.work.busy && win.work.loaded && !win.work.invalid && !win.work.featureError
                onClicked: win.shop.save()
            }
            Tool { visible: !win.making && !win.pending; text: "Open case"; glyph: win.narrow ? "" : "open"; onClicked: pick.open() }
            Tool { visible: !win.making && !win.pending; text: "Open run"; onClicked: folder.open() }
            Tool { visible: !win.making && !win.pending; text: "Verify"; objectName: "verify"; enabled: win.verified; onClicked: win.studio.verify() }
            Tool {
                visible: !win.making && !win.pending
                text: win.busy && win.rec.action==="run" ? "Running…" : win.narrow ? "Run" : "Run simulation"
                glyph: "play"; objectName: "run"; strong: true; enabled: !!win.rec["case"] && !!win.rec.planned_n
                onClicked: win.studio.calculate()
            }
            Tool { visible: !win.making && win.pending; objectName: "discardDraft"; text: "Discard"; onClicked: win.studio.design.discard() }
            Tool {
                visible: !win.making && win.pending; objectName: "applyDraft"; text: win.draft.linked ? "Apply and sync" : "Apply inputs"
                strong: true; enabled: !win.draft.error && !(win.draft.linked && win.draft.issue && !win.draft.retry)
                onClicked: win.studio.applyDesign()
            }
        }
    }
    footer: Rectangle {
        height: 34; color: "white"
        Rectangle { width: parent.width; height: 1; color: "#D6E2E7" }
        RowLayout {
            visible: !win.making
            anchors.fill: parent; anchors.leftMargin: 24; anchors.rightMargin: 17; spacing: 10
            Rectangle {
                width: 8; height: 8; radius: 4
                color: win.verified ? "#068D73" : (win.rec.error ? "#AE4629" : "#79919F")
            }
            Label {
                font.pixelSize: 12; font.weight: Font.Medium; color: "#28485B"
                text: win.busy ? "Working…" : win.pending ? "Unapplied draft" : win.verified ? "Motion verified"
                      : win.rec.error ? "No verified results" : "Case ready"
            }
            Label {
                font.pixelSize: 12; color: "#526C7C"
                text: win.verified ? "  /  " + win.rec.revision.slice(0,8) +
                      (win.rec.dirty === true ? " · local changes" : win.rec.dirty === false ? " · clean" : " · state unknown")
                      + "  /  " + win.rec.chart.count + " samples" : ""
            }
            Label {
                Layout.fillWidth: true; elide: Text.ElideMiddle; color: "#486478"
                textFormat: Text.PlainText; font.pixelSize: 12
                text: win.rec["case"] ? " /   Study 30   /   "+win.rec.name+"   ·   "+win.rec["case"].source : ""
            }
            Tool {
                text: "Motion PDF ↗"; flatStyle: true; visible: win.verified
                onClicked: Qt.openUrlExternally(win.rec.runUrl+"/motion.pdf")
            }
            Tool { text: "Job files ↗"; flatStyle: true; visible: !!win.rec.jobUrl; onClicked: Qt.openUrlExternally(win.rec.jobUrl) }
            Tool { text: "Run folder ↗"; flatStyle: true; visible: win.verified; onClicked: Qt.openUrlExternally(win.rec.runUrl) }
        }
        RowLayout {
            visible: win.making
            anchors.fill: parent; anchors.leftMargin: 20; anchors.rightMargin: 18; spacing: 12
            Label {
                Layout.fillWidth: true; textFormat: Text.PlainText; elide: Text.ElideMiddle
                font.pixelSize: 12; color: "#35566A"
                text: win.work.checking ? "Testing approach…" : win.work.busy ? "Inspecting STEP…" : win.work.message ||
                      (win.work.loaded ? (win.work.dirty ? "Unsaved changes   /   " : "")+
                      "Local STEP   /   "+win.work.filename+"   /   SHA-256   "+win.work.source.slice(0,12) :
                      "Local files only   /   Independent of the motion case")
            }
            Tool { text: "Workshop PDF ↗"; flatStyle: true; visible: !!win.work.report; onClicked: Qt.openUrlExternally(win.work.report) }
            Tool { text: "Plan folder ↗"; flatStyle: true; visible: !!win.work.folder; onClicked: Qt.openUrlExternally(win.work.folder) }
        }
    }
    Manufacture {
        id: shopPage
        visible: win.making
        anchors.fill: parent; anchors.margins: win.height<810 ? 12 : 18
        shop: win.shop
        canUsePump: !!win.draft.key && !win.draft.error && !win.busy
    }
    Loader {
        id: body
        visible: !win.making
        Connections {
            target: body.item
            function onInspect() { win.view=3 }
        }
        anchors.fill: parent; anchors.margins: win.height<810 ? 12 : 18
        Connections {
            target: win.studio
            function onChanged() {
                const result = win.studio.record
                if (!win.making && (win.view<3 || result.error)) win.view=0
                if (result.fine && win.view===4) win.view=3
                if (result["case"])
                    body.setSource("Workspace.qml", {studio:win.studio, record:result, view:Qt.binding(() => win.view)})
                else body.source = ""
            }
        }
    }
    Column {
        visible: !win.making && body.status !== Loader.Ready
        anchors.centerIn: parent; width: 630; spacing: 15
        BusyIndicator { visible: win.busy; running: visible; anchors.horizontalCenter: parent.horizontalCenter }
        Label {
            anchors.horizontalCenter: parent.horizontalCenter
            color: win.rec.error ? "#A83C27" : "#18384A"
            font.pixelSize: 23; font.weight: Font.DemiBold
            text: win.rec.exporting && win.busy ? "Generating STEP and verifying the cycle…" :
                  win.busy ? (win.rec.action === "open" ? "Checking case…" : win.rec.action === "verify"
                  ? "Checking files and motion…" : "Running and verifying the cycle…")
                  : win.rec.error ? (win.rec.action === "open" ? "Case rejected" :
                  win.rec.action === "verify" ? "Verification failed" : "Run failed") : "Open a Study 30 case"
        }
        Label {
            width: parent.width; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter
            textFormat: Text.PlainText; color: "#254759"; font.pixelSize: 16
            text: win.rec.error || ""
        }
        Label {
            width: parent.width; textFormat: Text.PlainText; elide: Text.ElideMiddle
            horizontalAlignment: Text.AlignHCenter; color: "#597183"
            text: win.rec.name || ""
        }
        Tool { visible: !win.busy; anchors.horizontalCenter: parent.horizontalCenter; text: "Load example"; onClicked: win.studio.example() }
    }
}
