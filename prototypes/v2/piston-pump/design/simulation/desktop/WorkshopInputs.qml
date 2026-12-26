pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: inputs
    required property var shop
    readonly property var setup: shop.state.setup
    readonly property bool small: width<301
    signal openLimits()
    spacing: small ? 7 : 9
    component Copy: Label {
        Layout.fillWidth: true; font.pixelSize: 12; color: "#41607A"
        textFormat: Text.PlainText; wrapMode: Text.Wrap; lineHeight: 1.17
    }
    component Title: Copy {
        font.pixelSize: 13; color: "#21465F"; font.weight: Font.DemiBold
    }
    component Field: TextField {
        id: entry
        required property string field
        objectName: "site-"+field
        text: inputs.setup[field] || ""
        maximumLength: 80; selectByMouse: true
        Layout.fillWidth: true; implicitHeight: 32
        color: "#075C8C"; placeholderTextColor: "#58758A"; font.pixelSize: 13
        leftPadding: 8; rightPadding: 8
        onTextEdited: inputs.shop.editWorkshop(field,text)
        onAccepted: nextItemInFocusChain().forceActiveFocus(Qt.TabFocusReason)
        background: Rectangle {
            radius: 5; color: "#F1F7FB"
            border.color: entry.activeFocus ? "#00877B" : "#CFDFEA"
        }
    }
    component Check: RowLayout {
        id: check
        required property string title
        required property string field
        Layout.fillWidth: true; spacing: 6
        Copy { text: check.title; font.pixelSize: 13; color: "#304E61" }
        ComboBox {
            id: choice
            objectName: "site-"+check.field
            Accessible.name: check.title
            Layout.preferredWidth: 109; implicitHeight: 31; font.pixelSize: 13
            model: ["Pending","Yes","No"]
            readonly property var codes: ["unknown","yes","no"]
            currentIndex: codes.indexOf(inputs.setup[check.field])
            onActivated: i => inputs.shop.editWorkshop(check.field,codes[i])
            background: Rectangle {
                radius: 5; color: choice.currentIndex===1 ? "#DAF5EA" :
                                  choice.currentIndex===2 ? "#FDE4DE" : "#FFF3DD"
                border.color: choice.visualFocus ? "#00877B" : "#E4E9E8"
            }
        }
    }
    RowLayout {
        Title { text: inputs.setup.name+"  /  "+(inputs.shop.state.site==="mechspace" ? "Student projects" : "Job request") }
        SmallButton {
            implicitHeight: 27; text: "UCL ↗"; hint: "Open the official workshop page"
            onClicked: Qt.openUrlExternally(inputs.setup.source)
        }
    }
    Copy { text: inputs.setup.guidance }
    Title { text: "Machine and source" }
    Field {
        field: "machine"; placeholderText: inputs.shop.state.values.process==="turn_mill" ? "Lathe and mill IDs" : "Machine name or ID"
        Accessible.name: placeholderText
    }
    Field { field: "evidence"; placeholderText: "Source and date of limits"; Accessible.name: placeholderText }
    RowLayout {
        Layout.fillWidth: true
        SmallButton {
            text: "Enter limits"; Layout.fillWidth: true; objectName: "enterLimits"
            onClicked: inputs.openLimits()
        }
        SmallButton {
            text: "Save setup"; Layout.fillWidth: true; objectName: "saveSetup"
            hint: "Keep the machine and limits locally for this workshop, route and axis"
            onClicked: inputs.shop.saveMachine()
        }
    }
    RowLayout {
        visible: inputs.shop.state.presets.length>0
        ComboBox {
            id: presets
            Layout.fillWidth: true; Layout.preferredWidth: 1; implicitHeight: 32; font.pixelSize: 12
            objectName: "machinePresets"; Accessible.name: "Saved machine setups"
            model: inputs.shop.state.presets
            ToolTip.visible: hovered; ToolTip.text: currentText
        }
        SmallButton { text: "Load"; objectName: "loadSetup"; onClicked: confirm.open() }
    }
    Dialog {
        id: confirm
        width: 390
        parent: Overlay.overlay; anchors.centerIn: parent; modal: true
        title: "Load machine limits?"
        standardButtons: Dialog.Ok | Dialog.Cancel
        Label {
            width: 350; wrapMode: Text.Wrap
            text: "This will replace the current machine and limits for this setup. The three job checks will return to Pending."
        }
        onAccepted: inputs.shop.loadMachine(presets.currentIndex)
    }
    Title { text: "Job checks"; Layout.topMargin: 3 }
    Check { title: "Project access"; field: "access" }
    Check { title: "Tools and fixtures"; field: "tools" }
    Check { title: "Stock and grade"; field: "stock_check" }
    Copy { text: "Record the workshop’s response. Changing the blank, grade or limits resets the checks." }
}
