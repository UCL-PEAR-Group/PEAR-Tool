pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls

TextField {
    id: input
    required property var shop
    required property string field
    objectName: "stock-"+field
    readonly property string value: shop.state.values[field] ?? ""
    text: value
    implicitHeight: 32; implicitWidth: 95
    font.pixelSize: 14; font.weight: Font.Medium
    horizontalAlignment: field==="material" ? Text.AlignLeft : Text.AlignRight
    leftPadding: 8; rightPadding: 8
    color: "#075C8C"; placeholderTextColor: "#577689"; selectByMouse: true
    maximumLength: 80
    Accessible.name: field
    onTextEdited: shop.edit(field,text)
    onActiveFocusChanged: if (activeFocus) selectAll()
    onAccepted: nextItemInFocusChain().forceActiveFocus(Qt.TabFocusReason)
    background: Rectangle {
        radius: 5; color: input.activeFocus ? "#FFFFFF" : "#F1F7FB"
        border.color: input.activeFocus ? "#00877B" : "#CEDFEA"
        border.width: input.activeFocus ? 2 : 1
    }
}
