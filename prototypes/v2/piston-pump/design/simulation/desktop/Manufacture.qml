pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

Item {
    id: page
    required property var shop
    required property bool canUsePump
    readonly property var state: shop.state
    readonly property int gap: width<1210 ? 10 : 15

    function browse() { files.open() }
    function replace(action,url) {
        if (state.busy) return
        confirm.action=action
        confirm.url=url
        if (state.dirty) confirm.open()
        else load()
    }
    function load() {
        if (confirm.action==="pump") shop.usePump()
        else shop.openFile(confirm.url)
    }
    FileDialog {
        id: files
        title: "Import a STEP model or reopen a PEAR manufacturing plan"
        nameFilters: ["STEP models and plans (*.step *.STEP *.stp *.STP *.json)", "All files (*)"]
        onAccepted: page.replace("file",selectedFile)
    }
    Dialog {
        id: confirm
        property string action
        property url url
        anchors.centerIn: parent; modal: true
        title: "Replace this manufacturing plan?"
        standardButtons: Dialog.Discard | Dialog.Cancel
        Label { text: "Unsaved machining inputs will be lost if the import succeeds." }
        onDiscarded: page.load()
    }

    ColumnLayout {
        anchors.fill: parent; spacing: 10
        Rectangle {
            Layout.fillWidth: true
            visible: !!page.state.error
            implicitHeight: failure.implicitHeight+20; color: "#FCEAE4"; radius: 7
            Label {
                id: failure; x: 14; y: 10; width: parent.width-28
                textFormat: Text.PlainText; wrapMode: Text.Wrap; color: "#963D23"
                text: page.state.error+(page.state.loaded && page.state.error.startsWith("Import") ? " The previous plan is still open." : "")
            }
        }
        Rectangle {
            visible: !page.state.loaded || page.state.busy
            Layout.fillWidth: true; Layout.fillHeight: true
            color: "#102B40"; radius: 10
            Column {
                anchors.centerIn: parent; width: Math.min(530,parent.width-64); spacing: 20
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    color: "#1B4658"; radius: 14; width: 72; height: 72
                    Glyph { visible: !page.state.busy; width: 44; height: width; anchors.centerIn: parent; name: "manufacture"; ink: "#92E1D5" }
                    BusyIndicator { anchors.centerIn: parent; visible: page.state.busy; running: visible; palette.dark: "#90DCCF" }
                }
                Label {
                    anchors.horizontalCenter: parent.horizontalCenter; font.pixelSize: 26; font.weight: Font.DemiBold
                    text: page.state.checking ? "Testing approach to B"+page.state.checking+"…" : page.state.busy ? "Inspecting STEP solids…" : "Plan a machining route"
                    color: "white"
                }
                Label {
                    width: parent.width; horizontalAlignment: Text.AlignHCenter
                    color: "#C7DCE7"; lineHeight: 1.35; font.pixelSize: 15; wrapMode: Text.Wrap
                    text: page.state.checking ? "Sweeping the tool assembly against the STEP solid and any clamp box." : page.state.busy ? "Checking geometry and preparing the 3D view locally."
                        : !page.shop.available ? "Install the optional CAD packages with python3 pear.py setup --cad, then reopen PEAR."
                        : "Drop a STEP file here to check the stock, machining limits and tools for each solid. You can also use the current pump geometry."
                }
                Row {
                    visible: page.shop.available
                    anchors.horizontalCenter: parent.horizontalCenter; spacing: 10
                    SmallButton {
                        primary: true; visible: !page.state.busy
                        text: "Import STEP or saved plan"; onClicked: page.browse()
                    }
                    SmallButton {
                        dark: true; visible: !page.state.busy; enabled: page.canUsePump
                        text: "Use current pump"; onClicked: page.replace("pump","")
                    }
                    SmallButton { dark: true; visible: page.state.busy; text: page.state.checking ? "Cancel test" : "Cancel import"; onClicked: page.shop.cancel() }
                }
                Label {
                    visible: !page.state.busy && page.shop.available
                    anchors.horizontalCenter: parent.horizontalCenter; color: "#A8C7D7"; font.pixelSize: 12
                    text: ".step   /   .stp   /   PEAR-plan.json      ·      Up to 100 MiB and 128 solids"
                }
            }
        }
        Loader {
            active: page.state.loaded
            visible: active && !page.state.busy
            Layout.fillWidth: true; Layout.fillHeight: true
            sourceComponent: RowLayout {
                spacing: page.gap
                ShopSetup {
                    shop: page.shop; Layout.fillHeight: true
                    Layout.preferredWidth: Math.max(287,Math.min(345,page.width*.25))
                }
                ShopPreview { shop: page.shop; selectedFeature: review.selectedFeature; overlay: review.overlay; Layout.fillWidth: true; Layout.fillHeight: true }
                ShopReview {
                    id: review
                    shop: page.shop; Layout.fillHeight: true
                    Layout.preferredWidth: Math.max(306,Math.min(390,page.width*.275))
                }
            }
        }
    }
    DropArea {
        id: drop
        anchors.fill: parent; enabled: page.visible && page.shop.available && !page.state.busy
        onEntered: drag => drag.accepted=drag.hasUrls && drag.urls.length===1
        onDropped: event => {
            if (event.hasUrls && event.urls.length===1) {
                page.replace("file",event.urls[0])
                event.acceptProposedAction()
            }
        }
        Rectangle {
            visible: drop.containsDrag; anchors.fill: parent; radius: 10
            border.width: 3; border.color: "#19B7A7"; color: "#BB103549"
            Label { anchors.centerIn: parent; font.pixelSize: 22; text: "Release to import"; color: "white" }
        }
    }
}
