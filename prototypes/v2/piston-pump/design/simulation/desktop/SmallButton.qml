import QtQuick
import QtQuick.Controls

Button {
    id: button
    property bool primary: false
    property bool dark: false
    property string hint: ""
    implicitHeight: 33
    implicitWidth: Math.ceil(contentItem.implicitWidth)+22
    ToolTip.visible: hovered && !!hint
    ToolTip.delay: 400
    ToolTip.text: hint
    contentItem: Text {
        text: button.text
        font.pixelSize: 13; font.weight: Font.DemiBold
        color: !button.enabled ? "#8495A3" : button.primary ? "white" : button.dark ? "#E4F0F6" : "#194259"
        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
    }
    background: Rectangle {
        radius: 6
        color: !button.enabled ? "#EEF2F5" : button.primary ? (button.hovered ? "#005F57" : "#00796D")
             : button.dark ? (button.hovered ? "#375F76" : "#1D4359") : (button.hovered ? "#EDF6F6" : "#FFFFFF")
        border.color: button.visualFocus ? "#17B39D" : button.primary ? "transparent" : button.dark ? "#416576" : "#CFDBE3"
        border.width: button.visualFocus ? 2 : 1
    }
}
