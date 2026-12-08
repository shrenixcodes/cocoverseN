# Component definitions for repeated objects: furniture, doors and windows,
# columns, screens, trees, chhatris and lights. Each definition is built once
# and reused by every instance.
module Cocoversen
  class ComponentLibrary
    include Primitives

    def initialize(model, mats, catalogue)
      @model = model
      @m = mats
      @catalogue = catalogue
      @cache = {}
    end

    def place(ents, definition, x, y, z, rot_deg = 0, scale = 1.0)
      t = Geom::Transformation.translation(Geom::Vector3d.new(x.m, y.m, z.m))
      t *= Geom::Transformation.rotation(ORIGIN, Z_AXIS, rot_deg * Math::PI / 180.0) if rot_deg != 0
      t *= Geom::Transformation.scaling(ORIGIN, scale) if scale != 1.0
      ents.add_instance(definition, t)
    end

    def define(key, name)
      @cache[key] ||= begin
        d = @model.definitions.add(name)
        yield d.entities
        d
      end
    end

    # -- Furniture -------------------------------------------------------------

    def furniture(name)
      w, d, h = @catalogue.fetch(name)
      define("furniture:#{name}", "Furniture - #{name.tr('_', ' ')}") do |e|
        build_furniture(e, name, w.to_f, d.to_f, h.to_f)
      end
    end

    def chair(e, x, y, rot_back)
      box(e, x - 0.23, y - 0.23, 0.42, x + 0.23, y + 0.23, 0.48, @m['fabric_accent'])
      bx, by = { n: [0, 0.2], s: [0, -0.2], e: [0.2, 0], w: [-0.2, 0] }[rot_back]
      if bx.zero?
        box(e, x - 0.23, y + by - 0.03, 0.48, x + 0.23, y + by + 0.03, 0.9, @m['teak'])
      else
        box(e, x + bx - 0.03, y - 0.23, 0.48, x + bx + 0.03, y + 0.23, 0.9, @m['teak'])
      end
      [[-1, -1], [1, -1], [1, 1], [-1, 1]].each do |sx, sy|
        lx = x + sx * 0.19
        ly = y + sy * 0.19
        box(e, lx - 0.025, ly - 0.025, 0.0, lx + 0.025, ly + 0.025, 0.42, @m['teak'])
      end
    end

    def table_top(e, w, d, h, mat = nil)
      box(e, -w / 2, -d / 2, h - 0.04, w / 2, d / 2, h, mat || @m['teak'])
      box(e, -0.08, -0.08, 0.0, 0.08, 0.08, h - 0.04, @m['bronze'])
    end

    def build_furniture(e, name, w, d, h)
      m = @m
      case name
      when 'bed_king'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, 0.32, m['teak'])
        box(e, -w / 2 + 0.05, -d / 2 + 0.1, 0.32, w / 2 - 0.05, d / 2 - 0.02, h, m['fabric'])
        box(e, -w / 2, -d / 2, 0.0, w / 2, -d / 2 + 0.08, 1.25, m['teak'])
        box(e, -w / 2 - 0.55, -d / 2, 0.62, w / 2 + 0.55, -d / 2 + 0.06, 1.32, m['teak'])
        [-0.45, 0.45].each { |x| box(e, x - 0.35, -d / 2 + 0.15, h, x + 0.35, -d / 2 + 0.55, h + 0.15, m['porcelain']) }
        box(e, -w / 2 + 0.05, d / 2 - 0.65, h, w / 2 - 0.05, d / 2 - 0.02, h + 0.03, m['fabric_accent'])
      when 'nightstand'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h, m['teak'])
        cylinder(e, 0, 0, 0.07, h, h + 0.04, m['brass'], 8)
        cylinder(e, 0, 0, 0.02, h + 0.04, h + 0.24, m['bronze'], 6)
        cylinder(e, 0, 0, 0.14, h + 0.22, h + 0.42, m['lamp'], 10)
      when 'wardrobe', 'concierge_desk', 'washer', 'equipment', 'stage'
        mat = { 'washer' => m['steel'], 'equipment' => m['steel'], 'concierge_desk' => m['stone_counter'] }[name] || m['teak']
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h, mat)
      when 'desk', 'office_desk', 'workbench'
        box(e, -w / 2, -d / 2, h - 0.04, w / 2, d / 2, h, m['teak'])
        [[-1, -1], [1, -1], [1, 1], [-1, 1]].each do |sx, sy|
          x = sx * (w / 2 - 0.05)
          y = sy * (d / 2 - 0.05)
          box(e, x - 0.03, y - 0.03, 0.0, x + 0.03, y + 0.03, h - 0.04, m['bronze'])
        end
        chair(e, 0.0, d / 2 + 0.35, :n) if name == 'office_desk'
      when 'lounge_chair', 'armchair'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, 0.42, m['fabric'])
        box(e, -w / 2, -d / 2, 0.42, w / 2, -d / 2 + 0.18, h, m['fabric'])
        [-1, 1].each { |s| box(e, s * w / 2 - (s > 0 ? 0.12 : 0), -d / 2, 0.42, s * w / 2 + (s < 0 ? 0.12 : 0), d / 2, 0.62, m['fabric']) }
      when 'side_table', 'cocktail', 'bar_stool'
        r = w / 2
        mat = name == 'side_table' ? m['stone_counter'] : m['teak']
        cylinder(e, 0, 0, 0.05, 0.0, h - 0.04, m['bronze'], 8)
        cylinder(e, 0, 0, r, h - 0.04, h, mat, 16)
      when 'wc'
        box(e, -w / 2, -d / 2 + 0.2, 0.0, w / 2, d / 2, 0.42, m['porcelain'])
        box(e, -w / 2, -d / 2, 0.42, w / 2, -d / 2 + 0.2, h, m['porcelain'])
      when 'vanity', 'basin_counter'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h, m['stone_counter'])
        box(e, -0.25, -0.1, h, 0.25, 0.15, h + 0.12, m['porcelain'])
      when 'basin_pair'
        box(e, -w / 2, -d / 2, h - 0.12, w / 2, d / 2, h, m['stone_counter'])
        [-w / 4, w / 4].each { |x| box(e, x - 0.22, -0.12, h, x + 0.22, 0.16, h + 0.1, m['porcelain']) }
        box(e, -w / 2, -d / 2, h + 0.1, w / 2, -d / 2 + 0.02, h + 1.0, m['glass'])
      when 'urinal'
        box(e, -w / 2, -d / 2, 0.45, w / 2, d / 2, h + 0.45, m['porcelain'])
      when 'wc_accessible'
        box(e, -w / 2, -d / 2, 0.15, -w / 2 + 0.05, d / 2, h, m['teak'])
        box(e, w / 2 - 0.05, -d / 2, 0.15, w / 2, d / 2, h, m['teak'])
        box(e, -w / 2 + 0.15, -d / 2 + 0.2, 0.0, -w / 2 + 0.55, -d / 2 + 0.9, 0.45, m['porcelain'])
        box(e, -w / 2 + 0.6, -d / 2 + 0.1, 0.7, -w / 2 + 1.4, -d / 2 + 0.14, 0.74, m['steel'])
        box(e, w / 2 - 0.7, -d / 2 + 0.1, 0.0, w / 2 - 0.15, -d / 2 + 0.55, 0.85, m['porcelain'])
      when 'shower'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, 0.05, m['stone_counter'])
        box(e, -w / 2, d / 2 - 0.02, 0.05, w / 2, d / 2, h, m['glass'])
        box(e, -w / 2, -d / 2, 0.05, -w / 2 + 0.02, d / 2, h, m['glass'])
      when 'bathtub'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h, m['porcelain'])
      when 'daybed'
        [[-1, -1], [1, -1], [1, 1], [-1, 1]].each do |sx, sy|
          lx = sx * (w / 2 - 0.08)
          ly = sy * (d / 2 - 0.08)
          box(e, lx - 0.05, ly - 0.05, 0.0, lx + 0.05, ly + 0.05, 0.14, m['bronze'])
        end
        box(e, -w / 2, -d / 2, 0.14, w / 2, d / 2, 0.28, m['teak'])
        box(e, -w / 2 + 0.04, -d / 2 + 0.04, 0.28, w / 2 - 0.04, d / 2 - 0.04, h, m['fabric'])
        [-w / 2 + 0.16, w / 2 - 0.16].each do |bx|
          box(e, bx - 0.1, -d / 2 + 0.1, h, bx + 0.1, d / 2 - 0.1, h + 0.14, m['fabric_accent'])
        end
      when 'bistro_set'
        table_top(e, 0.7, 0.7, h)
        chair(e, 0, -0.65, :s)
        chair(e, 0, 0.65, :n)
      when 'table4'
        table_top(e, 1.0, 1.0, h)
        cylinder(e, 0, 0, 0.05, h, h + 0.16, m['brass'], 8)
        chair(e, 0, -0.85, :s)
        chair(e, 0, 0.85, :n)
        chair(e, -0.85, 0, :w)
        chair(e, 0.85, 0, :e)
      when 'table2'
        table_top(e, 0.8, 0.8, h)
        cylinder(e, 0, 0, 0.045, h, h + 0.14, m['brass'], 8)
        chair(e, 0, -0.7, :s)
        chair(e, 0, 0.7, :n)
      when 'round10'
        cylinder(e, 0, 0, 0.9, h - 0.04, h, m['fabric'], 20)
        cylinder(e, 0, 0, 0.08, 0.0, h - 0.04, m['bronze'], 8)
        10.times do |i|
          a = 2 * Math::PI * i / 10
          cylinder(e, 1.25 * Math.cos(a), 1.25 * Math.sin(a), 0.22, 0.0, 0.48, m['fabric_accent'], 10)
        end
      when 'lounge_set'
        box(e, -1.1, -d / 2 + 0.1, 0.0, 1.1, -d / 2 + 1.0, 0.12, m['teak'])
        box(e, -1.1, -d / 2 + 0.1, 0.12, 1.1, -d / 2 + 1.0, 0.42, m['fabric'])
        box(e, -1.1, -d / 2 + 0.1, 0.42, 1.1, -d / 2 + 0.3, 0.82, m['fabric'])
        [-0.75, 0.75].each { |px| box(e, px - 0.2, -d / 2 + 0.32, 0.42, px + 0.2, -d / 2 + 0.48, 0.72, m['fabric_accent']) }
        [-1, 1].each do |s|
          x = s * 1.3
          box(e, x - 0.42, 0.2, 0.0, x + 0.42, 1.05, 0.12, m['teak'])
          box(e, x - 0.42, 0.2, 0.12, x + 0.42, 1.05, 0.42, m['fabric_accent'])
          box(e, s > 0 ? x + 0.25 : x - 0.42, 0.2, 0.42, s > 0 ? x + 0.42 : x - 0.25, 1.05, 0.8, m['fabric_accent'])
        end
        box(e, -0.6, -0.35, 0.34, 0.6, 0.35, 0.4, m['stone_counter'])
        box(e, -0.5, -0.25, 0.0, 0.5, 0.25, 0.34, m['teak'])
      when 'feature_table'
        cylinder(e, 0, 0, 1.35, 0.0, 0.12, m['sandstone_dark'], 20)
        cylinder(e, 0, 0, 1.15, 0.12, h - 0.05, m['stone_counter'], 20)
        cylinder(e, 0, 0, 1.25, h - 0.05, h, m['sandstone_dark'], 20)
        revolve(e, 0, 0, [[0.35, h], [0.72, h + 0.22], [0.68, h + 0.26], [0.32, h + 0.08], [0.0, h + 0.08]], 16, m['brass'])
        sphere(e, 0.0, 0.0, h + 0.42, 0.36, m['foliage_dark'], 0.9, 10)
        sphere(e, 0.18, 0.12, h + 0.56, 0.24, m['foliage'], 0.85, 8)
        sphere(e, -0.16, -0.1, h + 0.52, 0.22, m['foliage_yellow'], 0.85, 8)
      when 'reception_desk', 'bar_counter', 'buffet_counter'
        top = name == 'buffet_counter' ? m['steel'] : m['stone_counter']
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h - 0.05, m['sandstone_dark'])
        box(e, -w / 2 - 0.05, -d / 2 - 0.05, h - 0.05, w / 2 + 0.05, d / 2 + 0.05, h, top)
      when 'boardroom'
        box(e, -2.4, -0.7, 0.71, 2.4, 0.7, 0.75, m['teak'])
        box(e, -1.8, -0.2, 0.0, 1.8, 0.2, 0.71, m['teak'])
        (-2..3).each do |i|
          x = -2.0 + 0.8 * (i + 2)
          next if x > 2.1
          cylinder(e, x, -1.1, 0.24, 0.0, 0.48, m['fabric_accent'], 10)
          cylinder(e, x, 1.1, 0.24, 0.0, 0.48, m['fabric_accent'], 10)
        end
      when 'wc_cubicle'
        box(e, -w / 2, -d / 2, 0.15, -w / 2 + 0.03, d / 2, h, m['teak'])
        box(e, w / 2 - 0.03, -d / 2, 0.15, w / 2, d / 2, h, m['teak'])
        box(e, -w / 2, -d / 2, 0.0, w / 2, -d / 2 + 0.15, 1.0, m['porcelain'])
        box(e, -0.2, -d / 2 + 0.15, 0.0, 0.2, -d / 2 + 0.75, 0.42, m['porcelain'])
      when 'kitchen_counter', 'kitchen_island'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h, m['steel'])
      when 'kitchen_sink'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h - 0.2, m['steel'])
        box(e, -w / 2, -d / 2, h - 0.2, w / 2, -d / 2 + 0.06, h, m['steel'])
        box(e, -w / 2, d / 2 - 0.06, h - 0.2, w / 2, d / 2, h, m['steel'])
        box(e, -w / 2, -d / 2 + 0.06, h - 0.2, -w / 2 + 0.06, d / 2 - 0.06, h, m['steel'])
        box(e, w / 2 - 0.06, -d / 2 + 0.06, h - 0.2, w / 2, d / 2 - 0.06, h, m['steel'])
        box(e, -0.03, -d / 2 + 0.06, h - 0.2, 0.03, d / 2 - 0.06, h, m['steel'])
      when 'kitchen_range'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h, m['bronze'])
        box(e, -w / 2, -d / 2, 2.0, w / 2, d / 2 + 0.1, 2.5, m['steel'])
      when 'shelving'
        [-1, 1].each { |s| box(e, s * w / 2 - (s > 0 ? 0.04 : 0), -d / 2, 0.0, s * w / 2 + (s < 0 ? 0.04 : 0), d / 2, h, m['steel']) }
        5.times { |i| z = 0.1 + i * (h - 0.15) / 4; box(e, -w / 2, -d / 2, z, w / 2, d / 2, z + 0.03, m['steel']) }
      when 'sun_lounger'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, 0.3, m['teak'])
        box(e, -w / 2 + 0.03, -d / 2 + 0.6, 0.3, w / 2 - 0.03, d / 2, 0.36, m['fabric'])
        ramp(e, [-w / 2 + 0.03, -d / 2, w / 2 - 0.03, -d / 2 + 0.6], 0.3, 0.85, 'S', m['fabric'])
      when 'umbrella'
        cylinder(e, 0, 0, 0.03, 0.0, 2.3, m['teak'], 6)
        revolve(e, 0, 0, [[w / 2, 2.2], [0.0, h]], 12, m['fabric'])
      when 'bench'
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h, m['sandstone'])
      when 'car'
        box(e, -w / 2, -d / 2, 0.25, w / 2, d / 2, 0.95, m['car'])
        box(e, -w / 2 + 0.1, -1.1, 0.95, w / 2 - 0.1, 1.0, h, m['glass'])
        [[-1, -1], [1, -1], [1, 1], [-1, 1]].each do |sx, sy|
          box(e, sx * w / 2 - 0.1 * sx - 0.1, sy * 1.4 - 0.32, 0.0, sx * w / 2 - 0.1 * sx + 0.1, sy * 1.4 + 0.32, 0.45, m['asphalt'])
        end
      else
        box(e, -w / 2, -d / 2, 0.0, w / 2, d / 2, h, m['teak'])
      end
    end

    # -- Openings --------------------------------------------------------------

    # Local frame: x along the wall from 0 to w, y across the wall, z from 0 to h.
    def opening(kind, w, h)
      key = format('opening:%s:%.2f:%.2f', kind, w, h)
      label = { 'window' => 'Window', 'glazed_door' => 'Glazed door', 'door' => 'Door', 'shutter' => 'Roller shutter' }[kind]
      define(key, format('%s %.2fx%.2f', label, w, h)) do |e|
        f = 0.07
        frame = kind == 'shutter' ? @m['steel'] : @m['bronze']
        box(e, 0, -0.05, 0, f, 0.05, h, frame)
        box(e, w - f, -0.05, 0, w, 0.05, h, frame)
        box(e, f, -0.05, h - f, w - f, 0.05, h, frame)
        box(e, f, -0.05, 0, w - f, 0.05, f, frame) if kind == 'window'
        case kind
        when 'door'
          box(e, f, -0.025, 0, w - f, 0.025, h - f, @m['teak'])
        when 'shutter'
          box(e, f, -0.03, 0, w - f, 0.03, h - f, @m['steel'])
        else
          bottom = kind == 'window' ? f : 0.0
          box(e, f, -0.006, bottom, w - f, 0.006, h - f, @m['glass'])
          mullions = ((w - 2 * f) / 1.3).floor
          mullions.times do |i|
            x = f + (w - 2 * f) * (i + 1) / (mullions + 1).to_f
            box(e, x - 0.025, -0.04, bottom, x + 0.025, 0.04, h - f, frame)
          end
          box(e, f, -0.04, 2.1 - 0.025, w - f, 0.04, 2.1 + 0.025, frame) if h > 2.8 && kind == 'glazed_door'
        end
      end
    end

    def jaali(length, height)
      key = format('jaali:%.2f:%.2f', length, height)
      define(key, format('Jaali screen %.2fx%.2f', length, height)) do |e|
        s = @m['sandstone']
        f = 0.06
        box(e, 0, -0.05, 0, length, 0.05, f, s)
        box(e, 0, -0.05, height - f, length, 0.05, height, s)
        box(e, 0, -0.05, 0, f, 0.05, height, s)
        box(e, length - f, -0.05, 0, length, 0.05, height, s)
        n = ((length - 2 * f) / 0.16).floor
        n.times do |i|
          x = f + (length - 2 * f) * (i + 0.5) / n
          box(e, x - 0.02, -0.04, f, x + 0.02, 0.04, height - f, s)
        end
        rows = ((height - 2 * f) / 0.32).floor
        rows.times do |j|
          z = f + (height - 2 * f) * (j + 0.5) / rows
          box(e, f, -0.04, z - 0.02, length - f, 0.04, z + 0.02, s)
        end
      end
    end

    # -- Structure -------------------------------------------------------------

    def column(size, height)
      key = format('column:%.2f:%.2f', size, height)
      define(key, format('Column %.2f sq x %.2f', size, height)) do |e|
        s = size / 2.0
        b = s + 0.08
        c = s + 0.1
        box(e, -b, -b, 0, b, b, 0.3, @m['sandstone_dark'])
        box(e, -s, -s, 0.3, s, s, height - 0.25, @m['sandstone'])
        box(e, -c, -c, height - 0.25, c, c, height, @m['sandstone_dark'])
      end
    end

    def chhatri(size, plinth)
      key = format('chhatri:%.2f:%.2f', size, plinth)
      define(key, format('Chhatri %.1f m', size)) do |e|
        s = size / 2.0
        st = @m['sandstone']
        box(e, -s - 0.4, -s - 0.4, 0, s + 0.4, s + 0.4, plinth, @m['sandstone_dark']) if plinth > 0
        z = plinth
        [[-1, -1], [1, -1], [1, 1], [-1, 1]].each do |sx, sy|
          x = sx * (s - 0.25)
          y = sy * (s - 0.25)
          box(e, x - 0.15, y - 0.15, z, x + 0.15, y + 0.15, z + 2.6, st)
        end
        box(e, -s - 0.3, -s - 0.3, z + 2.6, s + 0.3, s + 0.3, z + 2.72, @m['sandstone_dark'])
        box(e, -s, -s, z + 2.72, s, s, z + 3.0, st)
        r = size * 0.34
        revolve(e, 0, 0, [[r, z + 3.0], [r, z + 3.35]], 8, st)
        dome = (0..5).map { |i| a = Math::PI / 2 * i / 5; [r * 1.05 * Math.cos(a), z + 3.35 + r * 1.1 * Math.sin(a)] }
        dome[-1][0] = 0.0
        revolve(e, 0, 0, dome, 16, st)
        cylinder(e, 0, 0, 0.05, z + 3.35 + r * 1.1, z + 3.35 + r * 1.1 + 0.6, @m['brass'], 6)
      end
    end

    # -- Landscape -------------------------------------------------------------

    TREES = {
      'neem' => { trunk: 3.0, r: 3.2, squash: 0.75, mat: 'foliage', blobs: 3 },
      'peepal' => { trunk: 3.4, r: 4.2, squash: 0.7, mat: 'foliage_dark', blobs: 3 },
      'khejri' => { trunk: 2.6, r: 3.0, squash: 0.45, mat: 'foliage_olive', blobs: 2 },
      'amaltas' => { trunk: 2.4, r: 2.4, squash: 0.8, mat: 'foliage_yellow', blobs: 2 },
      'orchard' => { trunk: 1.4, r: 1.8, squash: 0.8, mat: 'foliage', blobs: 1 },
      'shrub' => { trunk: 0.0, r: 0.7, squash: 0.75, mat: 'hedge', blobs: 1 }
    }.freeze

    def tree(type)
      define("tree:#{type}", "Tree - #{type}") do |e|
        if type == 'palm'
          revolve(e, 0, 0, [[0.22, 0.0], [0.17, 4.5], [0.13, 8.2]], 8, @m['bark'])
          revolve(e, 0, 0, [[0.14, 8.1], [0.18, 8.65], [0.0, 8.85]], 8, @m['foliage_dark'])
          12.times do |i|
            a = 2 * Math::PI * i / 12
            ca, sa = Math.cos(a), Math.sin(a)
            sx, sy = -0.32 * sa, 0.32 * ca
            base = pt(0.1 * ca, 0.1 * sa, 8.65)
            mid_l = pt(1.7 * ca + sx, 1.7 * sa + sy, 9.25)
            mid_c = pt(1.8 * ca, 1.8 * sa, 9.40)
            mid_r = pt(1.7 * ca - sx, 1.7 * sa - sy, 9.25)
            tip = pt(3.3 * ca, 3.3 * sa, 7.65)
            mat = i.even? ? @m['foliage'] : @m['foliage_dark']
            face(e, [base, mid_l, mid_c], mat)
            face(e, [base, mid_c, mid_r], mat)
            face(e, [mid_l, tip, mid_c], mat)
            face(e, [mid_c, tip, mid_r], mat)
          end
        else
          spec = TREES.fetch(type)
          cylinder(e, 0, 0, 0.22, 0.0, spec[:trunk] + spec[:r] * 0.4, @m['bark'], 8) if spec[:trunk] > 0
          r = spec[:r]
          base = spec[:trunk] + r * spec[:squash]
          sphere(e, 0, 0, base, r, @m[spec[:mat]], spec[:squash], 12)
          if spec[:blobs] > 1
            sphere(e, r * 0.55, r * 0.2, base + 0.3, r * 0.7, @m[spec[:mat]], spec[:squash], 10)
            sphere(e, -r * 0.45, -r * 0.35, base + 0.2, r * 0.65, @m[spec[:mat]], spec[:squash], 10) if spec[:blobs] > 2
          end
        end
      end
    end

    def light(type)
      define("light:#{type}", type == 'bollard' ? 'Light - bollard' : 'Light - lantern post') do |e|
        if type == 'bollard'
          box(e, -0.1, -0.1, 0.0, 0.1, 0.1, 0.75, @m['bronze'])
          box(e, -0.09, -0.09, 0.75, 0.09, 0.09, 0.85, @m['lamp'])
          box(e, -0.11, -0.11, 0.85, 0.11, 0.11, 0.9, @m['bronze'])
        else
          box(e, -0.15, -0.15, 0.0, 0.15, 0.15, 0.4, @m['sandstone_dark'])
          box(e, -0.05, -0.05, 0.4, 0.05, 0.05, 3.0, @m['bronze'])
          box(e, -0.16, -0.16, 3.0, 0.16, 0.16, 3.4, @m['lamp'])
          box(e, -0.2, -0.2, 3.4, 0.2, 0.2, 3.5, @m['bronze'])
        end
      end
    end
  end
end
