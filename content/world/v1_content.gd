class_name V1Content
extends RefCounted

const PLANT_ORDER := [
	"sunflower", "clover", "mint", "lavender", "moss", "reed",
	"bean", "fern", "aster", "sedge", "rosemary", "yarrow", "rabbit"
]

const RESIDENTS := {
	"aho": {"display_name": "阿禾", "role": "生态园照料者"},
	"ximu": {"display_name": "溪木", "role": "湿地守护者"},
	"xiaoman": {"display_name": "小满", "role": "种子记录员"}
}

static func definitions() -> Dictionary:
	var result := M0Content.definitions()
	result["aster"] = _plant("aster", "紫菀", ["flower"], [1, 2], [1, 2], [0, 1])
	result["sedge"] = _plant("sedge", "莎草", ["groundcover", "water_loving"], [0, 2], [2, 2], [0, 2])
	result["rosemary"] = _plant("rosemary", "迷迭香", ["aroma"], [2, 2], [0, 1], [1, 2])
	result["yarrow"] = _plant("yarrow", "蓍草", ["flower", "groundcover"], [1, 2], [0, 1], [0, 2])
	result["firefly"] = LifeDefinition.new({
		"id": "firefly",
		"display_name": "萤火虫",
		"life_type": "animal",
		"traits": ["wetland_visitor"],
		"sun_range": [0, 1],
		"moisture_range": [2, 2],
		"soil_range": [0, 2]
	})
	return result

static func _plant(
	id: String,
	display_name: String,
	traits: Array,
	sun_range: Array,
	moisture_range: Array,
	soil_range: Array
) -> LifeDefinition:
	return LifeDefinition.new({
		"id": id,
		"display_name": display_name,
		"life_type": "plant",
		"traits": traits,
		"sun_range": sun_range,
		"moisture_range": moisture_range,
		"soil_range": soil_range
	})
