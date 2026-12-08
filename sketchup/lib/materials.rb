# Material palette and tags (layers) used by the hotel model.
module Cocoversen
  module Materials
    PALETTE = {
      'sandstone' => [214, 182, 136],
      'sandstone_dark' => [176, 140, 98],
      'plaster' => [238, 228, 208],
      'plaster_int' => [246, 243, 236],
      'terracotta' => [172, 84, 52],
      'teak' => [122, 80, 46],
      'teak_deck' => [152, 106, 68],
      'kota' => [170, 172, 152],
      'concrete' => [192, 190, 184],
      'glass' => [168, 200, 212, 0.35],
      'water' => [62, 132, 160, 0.85],
      'water_pool' => [58, 170, 196, 0.85],
      'lawn' => [112, 148, 70],
      'lawn_court' => [96, 140, 64],
      'ground' => [184, 170, 120],
      'context' => [206, 190, 150],
      'asphalt' => [74, 74, 76],
      'grasscrete' => [146, 152, 108],
      'line_white' => [242, 242, 238],
      'bronze' => [88, 70, 52],
      'steel' => [172, 174, 178],
      'fabric' => [228, 216, 194],
      'fabric_accent' => [152, 92, 62],
      'porcelain' => [250, 250, 248],
      'stone_counter' => [222, 216, 204],
      'foliage' => [72, 106, 52],
      'foliage_dark' => [50, 80, 40],
      'foliage_olive' => [124, 130, 72],
      'foliage_yellow' => [226, 186, 48],
      'bark' => [98, 78, 60],
      'hedge' => [62, 96, 46],
      'lamp' => [255, 226, 160],
      'car' => [118, 122, 130],
      'brass' => [190, 150, 72]
    }.freeze

    TAGS = [
      'Site', 'Level 0 - Ground floor', 'Level 1 - First floor', 'Structure', 'External walls',
      'Internal walls', 'Doors & windows', 'Roofs', 'Furniture', 'Landscape', 'Water features',
      'Lighting', 'Circulation', 'Service areas'
    ].freeze

    module_function

    def install(model)
      mats = {}
      PALETTE.each do |name, (r, g, b, alpha)|
        m = model.materials[name] || model.materials.add(name)
        m.color = Sketchup::Color.new(r, g, b)
        m.alpha = alpha if alpha
        mats[name] = m
      end
      tags = {}
      TAGS.each do |name|
        tags[name] = model.layers[name] || model.layers.add(name)
      end
      [mats, tags]
    end
  end
end
