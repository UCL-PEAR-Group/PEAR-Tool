pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls

Item {
    id: cell
    required property var design
    required property var field
    required property string prefix
    readonly property string value: design.state.raw[field.key] ?? ""
    readonly property bool modified: value!==design.state.original[field.key]
    readonly property string ink: modified ? "#905017" : "#075C8C"
    implicitHeight: 32; implicitWidth: 108
    signal focused()
    component Frame: Rectangle {
        required property bool focused
        radius: 5
        color: cell.modified ? "#FFF5DD" : focused ? "#FFFFFF" : "#F1F7FB"
        border.color: focused ? "#00877B" : cell.modified ? "#EFBC71" : "#CEDFEA"
        border.width: focused ? 2 : 1
    }
    TextField {
        id: input
        anchors.fill: parent; visible: !cell.field.options.length
        objectName: visible ? cell.prefix+cell.field.key : ""
        Accessible.name: cell.field.label+" "+cell.field.unit
        font.pixelSize: cell.value.length>14 ? 13 : 14; font.weight: Font.Medium
        horizontalAlignment: Text.AlignRight; leftPadding: 8; rightPadding: 9
        color: cell.ink; selectByMouse: true
        text: cell.value
        ToolTip.visible: hovered && contentWidth>width-leftPadding-rightPadding
        ToolTip.text: cell.value
        onTextEdited: cell.design.edit(cell.field.key,text)
        onActiveFocusChanged: {
            if (activeFocus) { cell.focused(); selectAll() }
            else { deselect(); cursorPosition=text.length }
        }
        onAccepted: nextItemInFocusChain().forceActiveFocus(Qt.TabFocusReason)
        background: Frame { focused: input.activeFocus }
    }
    ComboBox {
        id: list
        anchors.fill: parent; visible: !!cell.field.options.length
        objectName: visible ? cell.prefix+cell.field.key : ""
        Accessible.name: cell.field.label
        model: cell.field.options
        currentIndex: cell.field.options.indexOf(cell.value)
        onActivated: index => cell.design.edit(cell.field.key, cell.field.options[index])
        onActiveFocusChanged: if (activeFocus) cell.focused()
        contentItem: Label {
            text: list.displayText; color: cell.ink; leftPadding: 6
            verticalAlignment: Text.AlignVCenter; font.pixelSize: 14; font.weight: Font.Medium
        }
        background: Frame { focused: list.activeFocus }
    }
}
