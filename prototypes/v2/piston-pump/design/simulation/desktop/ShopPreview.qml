pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: pane
    required property var shop
    required property var selectedFeature
    required property var overlay
    readonly property var work: shop.state
    readonly property var part: work.part
    readonly property var raw: work.values
    readonly property bool small: height<680
    spacing: small ? 10 : 14
    Rectangle {
        Layout.fillHeight: true; Layout.fillWidth: true
        color: "#102B40"; radius: 10; clip: true
        ColumnLayout {
            anchors.fill: parent; spacing: 0
            RowLayout {
                Layout.fillWidth: true; Layout.preferredHeight: pane.small ? 50 : 59
                Layout.leftMargin: 13; Layout.rightMargin: 12; spacing: 10
                ComboBox {
                    id: solids
                    objectName: "solidPicker"
                    Accessible.name: "STEP solid"
                    Layout.fillWidth: true; Layout.minimumWidth: 90
                    model: pane.work.parts
                    currentIndex: pane.work.selected
                    onActivated: i => pane.shop.select(i)
                    background: Rectangle { color: "#EFF6F8"; radius: 6 }
                }
                Label { text: (pane.work.selected+1)+" / "+pane.work.parts.length; color: "#D9ECF3"; font.pixelSize: 13 }
                SmallButton {
                    id: stock
                    objectName: "showBlank"
                    checkable: true; checked: true; dark: true
                    text: checked ? "Hide blank" : "Show blank"
                    enabled: !pane.work.invalid
                    onClicked: scene.fit()
                }
            }
            Item {
                Layout.fillWidth: true; Layout.fillHeight: true
                SolidView {
                    id: scene
                    objectName: "stepView"
                    anchors.fill: parent
                    imported: true; draft: ({key:pane.work.token, geometryError:""})
                    design: pane.shop; mode: 0; position: 0
                    access: pane.overlay
                    marker: pane.selectedFeature.marker || [0]
                    blank: stock.checked ? pane.work.stock : [0]
                }
                Orientation { viewport: scene; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 4 }
                Row {
                    x: 14; y: 15; spacing: 7
                    visible: stock.checked && !pane.work.invalid
                    Rectangle { width: 17; height: 2; color: "#FFBF57"; y: 7 }
                    Label { text: "Stock envelope"; color: "#FFD07B"; font.pixelSize: 12 }
                }
                Row {
                    x: 14; y: stock.checked ? 36 : 15; spacing: 7
                    visible: scene.marker[0]===1
                    Rectangle { width: 17; height: 2; color: "#42EACF"; y: 7 }
                    Label { text: "Feature "+(pane.selectedFeature.id || ""); color: "#73F2D9"; font.pixelSize: 12 }
                }
                Column {
                    x: 14; y: stock.checked ? 57 : 36; spacing: 6
                    visible: scene.access[0]===1
                    Row {
                        spacing: 7
                        Rectangle { width: 17; height: 2; color: "#C598FF"; y: 7 }
                        Label { text: "Tool at depth"; color: "#DDC5FF"; font.pixelSize: 12 }
                    }
                    Row {
                        visible: scene.access.length===18; spacing: 7
                        Rectangle { width: 17; height: 2; color: "#FF826D"; y: 7 }
                        Label { text: "Fixture"; color: "#FFAC98"; font.pixelSize: 12 }
                    }
                }
                Row {
                    anchors.bottom: parent.bottom; anchors.left: parent.left; anchors.margins: 10; spacing: 5
                    SmallButton { dark: true; text: "−"; onClicked: scene.scaleBy(.8); hint: "Zoom out" }
                    SmallButton { dark: true; text: "+"; onClicked: scene.scaleBy(1.25); hint: "Zoom in" }
                    SmallButton { dark: true; text: "Fit"; onClicked: scene.fit() }
                    SmallButton { dark: true; text: "Reset"; onClicked: scene.home() }
                }
                SmallButton {
                    anchors.bottom: parent.bottom; anchors.right: parent.right; anchors.margins: 10
                    dark: true; text: "Along "+pane.raw.axis
                    onClicked: scene.camera(pane.raw.axis==="Z" ? 90 : 0,pane.raw.axis==="X" ? 90 : 0)
                }
            }
            RowLayout {
                Layout.fillWidth: true; Layout.leftMargin: 12; Layout.rightMargin: 12; Layout.preferredHeight: pane.small ? 49 : 58
                Repeater {
                    model: pane.part.size_mm
                    Column {
                        required property real modelData
                        required property int index
                        Layout.fillWidth: true
                        Label {
                            text: ["X","Y","Z"][parent.index]+"  /  mm"
                            color: ["#FFA38C","#80E3B4","#87CCFF"][parent.index]; font.pixelSize: 11; font.bold: true
                        }
                        Label { text: parent.modelData.toFixed(3); color: "white"; font.pixelSize: 14; font.weight: Font.DemiBold }
                    }
                }
                Column {
                    Label { text: "Volume  /  cm³"; color: "#B8D3E3"; font.pixelSize: 11 }
                    Label { text: (pane.part.volume_mm3/1000).toFixed(3); color: "white"; font.pixelSize: 14; font.weight: Font.DemiBold }
                }
            }
        }
    }
    Rectangle {
        Layout.fillWidth: true; implicitHeight: gradeForm.implicitHeight+26
        color: "white"; radius: 10; border.color: "#D4E1E7"
        ColumnLayout {
            id: gradeForm
            anchors.fill: parent; anchors.margins: 13; spacing: 8
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                Label { text: "Material"; font.pixelSize: 16; font.weight: Font.DemiBold; color: "#16374D" }
                Item { Layout.fillWidth: true }
                Label {
                    Layout.maximumWidth: pane.width-135; elide: Text.ElideRight; font.pixelSize: 12
                    color: pane.work.ref.url ? "#00766C" : "#567082"
                    text: pane.work.ref.url ? pane.work.ref.label+" ↗" : pane.work.ref.label
                    MouseArea {
                        anchors.fill: parent; enabled: !!pane.work.ref.url
                        cursorShape: Qt.PointingHandCursor
                        onClicked: Qt.openUrlExternally(pane.work.ref.url)
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true; spacing: 8
                ColumnLayout {
                    Layout.fillWidth: true; Layout.minimumWidth: 110; spacing: 4
                    Label { text: "Grade"; color: "#49667A"; font.pixelSize: 12 }
                    ComboBox {
                        id: grade
                        objectName: "stockGrade"; Accessible.name: "Stock grade"
                        Layout.fillWidth: true; implicitHeight: 32
                        model: ["Select grade",...pane.shop.grades,"Custom…"]
                        displayText: pane.raw.material || "Select grade"
                        readonly property int assigned: !pane.raw.material ? 0 : pane.shop.grades.includes(pane.raw.material)
                                      ? pane.shop.grades.indexOf(pane.raw.material)+1 : count-1
                        currentIndex: assigned
                        onActivated: i => {
                            if (i===count-1) {
                                customName.text=pane.shop.grades.includes(pane.raw.material) ? "" : pane.raw.material
                                custom.open()
                            } else pane.shop.edit("material",i ? model[i] : "")
                        }
                        background: Rectangle { color: "#F1F7FB"; border.color: "#CEDFEA"; radius: 5 }
                        Dialog {
                            id: custom
                            parent: Overlay.overlay; anchors.centerIn: parent
                            title: "Custom stock grade"; modal: true
                            standardButtons: Dialog.Ok | Dialog.Cancel
                            TextField { id: customName; width: 292; maximumLength: 80; placeholderText: "Grade and condition" }
                            onOpened: customName.forceActiveFocus()
                            onAccepted: pane.shop.edit("material",customName.text.trim())
                            onClosed: grade.currentIndex=Qt.binding(() => grade.assigned)
                        }
                    }
                }
                ColumnLayout {
                    spacing: 4
                    Label { text: "kg/m³"; color: "#49667A"; font.pixelSize: 12 }
                    ShopField { shop: pane.shop; field: "density"; implicitWidth: pane.width<475 ? 77 : 108; placeholderText: "Density" }
                }
                ColumnLayout {
                    spacing: 4
                    Label { text: "£/kg"; color: "#49667A"; font.pixelSize: 12 }
                    ShopField { shop: pane.shop; field: "price"; implicitWidth: pane.width<475 ? 73 : 93; placeholderText: "Price" }
                }
            }
        }
    }
}
