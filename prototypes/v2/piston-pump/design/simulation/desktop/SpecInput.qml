pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls

TextField {
    id: box
    required property var design
    required property string fieldKey
    required property string description
    property bool material: false
    readonly property bool modified: text!==design.state.originalSpec[fieldKey]
    objectName: "spec-"+fieldKey
    Accessible.name: description
    text: design.state.spec[fieldKey] ?? ""
    placeholderText: material ? "Unassigned" : "—"
    placeholderTextColor: "#6D8596"
    selectByMouse: true
    maximumLength: material ? 80 : 48
    implicitHeight: 33; implicitWidth: 76
    leftPadding: 7; rightPadding: 7
    horizontalAlignment: material ? Text.AlignLeft : Text.AlignRight
    color: modified ? "#8C4D14" : "#075C8C"
    font.pixelSize: 13; font.weight: Font.Medium
    background: Rectangle {
        radius: 5
        color: box.modified ? "#FFF5DD" : box.activeFocus ? "#FFFFFF" : "#F1F7FB"
        border.color: box.activeFocus ? "#00877B" : box.modified ? "#EFBC71" : "#CEDFEA"
        border.width: box.activeFocus ? 2 : 1
    }
    ToolTip.visible: hovered && contentWidth>width-leftPadding-rightPadding
    ToolTip.text: text
    onTextEdited: design.edit(fieldKey,text)
    onActiveFocusChanged: {
        if (activeFocus) selectAll()
        else { deselect(); cursorPosition=material ? 0 : text.length }
    }
    onAccepted: nextItemInFocusChain().forceActiveFocus(Qt.TabFocusReason)
}
