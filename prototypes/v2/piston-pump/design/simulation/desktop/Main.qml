pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

ApplicationWindow {
    id: win
    required property var studio
    readonly property var rec: studio.record
    readonly property bool busy: !!rec.busy
    readonly property bool verified: !!rec.fine
    width: 1376; height: 886
    minimumWidth: 1080; minimumHeight: 720
    visible: true
    color: "#EFF3F6"
    title: "PEAR V2  ·  Pump motion"
    font.family: "Inter"
    font.pixelSize: 14
    onClosing: close => { close.accepted = !busy }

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
    Dialog {
        id: details
        width: 625
        anchors.centerIn: parent
        modal: true
        title: "Run details"
        standardButtons: Dialog.Close
        contentItem: Column {
            spacing: 14
            Label {
                width: parent.width
                color: "#10394F"; wrapMode: Text.Wrap
                textFormat: Text.PlainText
                text: win.verified ? "Case SHA-256   " + win.rec.case_hash
                    + "\nRecorded revision   " + win.rec.revision
                    + "\nPython  " + win.rec.python + "    /    NumPy  " + win.rec.packages.numpy
                    + "    /    Matplotlib  " + win.rec.packages.matplotlib : ""
                font.pixelSize: 13; lineHeight: 1.5
            }
            Label {
                text: "Motion checks"; color: "#007467"; font.weight: Font.DemiBold
            }
            Label {
                width: parent.width
                color: "#10394F"; wrapMode: Text.Wrap
                text: win.verified ? "Intervals per beat   " + win.rec.coarse_n + "  →  " + win.rec.fine.intervals_per_beat
                    + "\nIdeal mean outlet flow   " + win.rec.fine.ideal_mean_L_min.toFixed(6) + " L/min"
                    + "\nMaximum relative beat-volume error   " + win.rec.fine.beat_volume_relative_error.toExponential(3)
                    + "\nMaximum balance residual   " + win.rec.fine.max_balance_residual_m3_s.toExponential(3) + " m³/s" : ""
                font.pixelSize: 14; lineHeight: 1.5
            }
            Label {
                width: parent.width
                color: "#10394F"; wrapMode: Text.Wrap; lineHeight: 1.3
                text: "The file hashes match the manifest and both motion summaries were recomputed. Revision and software versions are reported by the manifest. Verification does not establish measured delivery or solver accuracy."
            }
            Label {
                width: parent.width; wrapMode: Text.Wrap; color: "#006E65"; font.pixelSize: 13
                text: win.verified ? "Travel  G1.8–11, F2.17–24    /    Timing  F2.122–131    /    " +
                      (win.rec["case"].drive === "screw" ? "Screw  F2.138–140, F2.169–170" : "Disc  Study 28") : ""
            }
        }
    }
    component Tool: Button {
        id: ctl
        property bool strong: false
        property bool flatStyle: false
        implicitHeight: flatStyle ? 29 : 37
        implicitWidth: Math.ceil(contentItem.implicitWidth)+(flatStyle ? 12 : 32)
        font.pixelSize: 13; font.weight: Font.DemiBold
        enabled: !win.busy
        contentItem: Text {
            font: ctl.font; text: ctl.text
            color: ctl.strong ? "white" : (!ctl.enabled ? "#82919B" : (ctl.flatStyle ? "#007267" : "#1D394C"))
            verticalAlignment: Text.AlignVCenter; horizontalAlignment: Text.AlignHCenter
        }
        background: Rectangle {
            radius: 7
            color: ctl.strong ? (!ctl.enabled ? "#96B3B6" : (ctl.hovered ? "#005F56" : "#00796D"))
                  : (ctl.hovered ? "#E5F1F0" : (ctl.flatStyle ? "transparent" : "#FFFFFF"))
            border.color: ctl.visualFocus ? "#19A692" : (ctl.strong || ctl.flatStyle ? "transparent" : "#CCD8DF")
            border.width: ctl.visualFocus ? 2 : 1
        }
    }
    header: Rectangle {
        height: 68; color: "white"
        Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: "#D6E2E7" }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 24; anchors.rightMargin: 24; spacing: 10
            Rectangle {
                width: 36; height: 36; radius: 9; color: "#006E65"
                // Section symbol
                Rectangle { x: 7; y: 9; width: 22; height: 2; color: "#B4F5E3" }
                Rectangle { x: 7; y: 25; width: 22; height: 2; color: "#B4F5E3" }
                Rectangle { x: 5; y: 16; width: 14; height: 4; color: "white" }
                Rectangle { x: 17; y: 12; width: 6; height: 12; color: "white"; radius: 1 }
            }
            Label { text: "PEAR"; font.pixelSize: 21; font.bold: true; color: "#112F40"; font.letterSpacing: 0.7 }
            Label { text: "V2"; color: "#00796D"; font.weight: Font.DemiBold; font.pixelSize: 14 }
            Rectangle { width: 1; height: 24; color: "#D0DDE2"; Layout.leftMargin: 9; Layout.rightMargin: 9 }
            Label { text: "Pump motion"; font.weight: Font.Medium; font.pixelSize: 16; color: "#3D586A" }
            Item { Layout.fillWidth: true }
            Tool { text: "Open case"; onClicked: pick.open() }
            Tool { text: "Open existing run"; onClicked: folder.open() }
            Tool { text: "Verify"; objectName: "verify"; enabled: win.verified; onClicked: win.studio.verify() }
            Tool {
                text: win.busy && win.rec.action === "run" ? "Running…" : "Run"
                objectName: "run"
                implicitWidth: 91; strong: true; enabled: !!win.rec["case"]
                onClicked: win.studio.calculate()
            }
        }
    }
    footer: Rectangle {
        height: 38; color: "white"
        Rectangle { width: parent.width; height: 1; color: "#D6E2E7" }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 24; anchors.rightMargin: 17; spacing: 10
            Rectangle {
                width: 8; height: 8; radius: 4
                color: win.verified ? "#068D73" : (win.rec.error ? "#AE4629" : "#79919F")
            }
            Label {
                font.pixelSize: 12; font.weight: Font.Medium; color: "#28485B"
                text: win.busy ? "Working…" : win.verified ? "Files and motion reductions verified"
                      : win.rec.error ? "No verified results" : "Case ready"
            }
            Label {
                font.pixelSize: 12; color: "#526C7C"
                text: win.verified ? "  /  " + win.rec.revision.slice(0,8) +
                      (win.rec.dirty === true ? " · local changes" : win.rec.dirty === false ? " · clean" : " · state unknown")
                      + "  /  " + win.rec.chart.count + " samples" : ""
            }
            Item { Layout.fillWidth: true }
            Tool { text: "Run details"; objectName: "details"; flatStyle: true; visible: win.verified; onClicked: details.open() }
            Tool { text: "Job files ↗"; flatStyle: true; visible: !!win.rec.jobUrl; onClicked: Qt.openUrlExternally(win.rec.jobUrl) }
            Tool { text: "Run folder ↗"; flatStyle: true; visible: win.verified; onClicked: Qt.openUrlExternally(win.rec.runUrl) }
        }
    }
    Loader {
        id: body
        anchors.fill: parent
        Connections {
            target: win.studio
            function onChanged() {
                const result = win.studio.record
                if (result["case"])
                    body.setSource("Workspace.qml", {studio:win.studio, record:result})
                else body.source = ""
            }
        }
    }
    Column {
        visible: body.status !== Loader.Ready
        anchors.centerIn: parent; width: 630; spacing: 15
        BusyIndicator { visible: win.busy; running: visible; anchors.horizontalCenter: parent.horizontalCenter }
        Label {
            anchors.horizontalCenter: parent.horizontalCenter
            color: win.rec.error ? "#A83C27" : "#18384A"
            font.pixelSize: 23; font.weight: Font.DemiBold
            text: win.busy ? (win.rec.action === "open" ? "Checking case…" : win.rec.action === "verify"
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
