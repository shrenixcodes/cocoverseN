# Builds every building in layout.json: plinths, slabs, walls with openings,
# columns, stairs, lifts, railings, screens, roofs and furniture.
module Cocoversen
  class ArchitectureBuilder
    include Primitives

    LEVEL_TAGS = { 'L0' => 'Level 0 - Ground floor', 'L1' => 'Level 1 - First floor' }.freeze

    def initialize(model, mats, tags, library, log)
      @model = model
      @m = mats
      @tags = tags
      @lib = library
      @log = log
    end

    def build(parent, buildings, rooms = [])
      root = parent.add_group
      root.name = 'Buildings'
      by_b = rooms.group_by { |r| r['building'] }
      buildings.each { |b| build_building(root.entities, b, by_b[b['id']] || []) }
      root
    end

    private

    def group(ents, name, tag = nil)
      g = ents.add_group
      g.name = name
      g.layer = @tags[tag] if tag
      g
    end

    def build_building(ents, b, rooms)
      tag = b['zone'] == 'service' ? 'Service areas' : nil
      bg = group(ents, b['name'], tag)
      e = bg.entities

      unless b['plinths'].empty?
        pg = group(e, 'Plinth', 'Structure')
        h = (b['plinth_h'] || 0.6).to_f
        b['plinths'].each { |r| rect_box(pg.entities, r, 0.0, h, @m['sandstone_dark'], @m['kota']) }
      end

      b['levels'].each_key do |lvl|
        next unless level_content?(b, lvl)
        lg = group(e, LEVEL_TAGS.fetch(lvl), LEVEL_TAGS.fetch(lvl))
        build_level(lg.entities, b, lvl)
      end

      build_columns(e, b)
      build_roofs(e, b, rooms)
      build_extras(e, b)
      @log.call("  #{b['name']}: #{b['walls'].length} walls, #{b['columns'].length} columns")
    end

    def level_content?(b, lvl)
      z = b['levels'][lvl]['z']
      (lvl != 'L0' && b['slabs'].any? { |s| (s['z'] - z).abs < 0.01 }) ||
        b['walls'].any? { |w| w['level'] == lvl } ||
        b['railings'].any? { |r| (r['z'] - z).abs < 0.01 } ||
        b['screens'].any? { |s| (s['z'] - z).abs < 0.01 } ||
        b['stairs'].any? { |s| (s['z0'] - z).abs < 0.01 } ||
        (b['pergolas'] || []).any? { |p| (p['z'] - z).abs < 0.01 } ||
        b['furniture'].any? { |f| f['level'] == lvl && !f['items'].empty? }
    end

    def build_level(e, b, lvl)
      z = b['levels'][lvl]['z']
      slabs = lvl == 'L0' ? [] : b['slabs'].select { |s| (s['z'] - z).abs < 0.01 }
      unless slabs.empty?
        sg = group(e, 'Floor slab', 'Structure')
        slabs.each { |s| rect_box(sg.entities, s['rect'], s['z'] - s['t'], s['z'], @m['concrete'], @m['kota']) }
      end

      walls = b['walls'].select { |w| w['level'] == lvl }
      ext_walls = walls.select { |w| w['kind'] == 'ext' }
      int_walls = walls.reject { |w| w['kind'] == 'ext' }
      has_ops = walls.any? { |w| w['openings'].any? { |o| o['kind'] != 'pass' } }
      ext = ext_walls.empty? ? nil : group(e, 'External walls', 'External walls')
      int = int_walls.empty? ? nil : group(e, 'Internal walls', 'Internal walls')
      ops = has_ops ? group(e, 'Doors & windows', 'Doors & windows') : nil
      has_l1 = lvl == 'L0' && b['levels'].key?('L1')
      walls.each do |w|
        target = w['kind'] == 'ext' ? ext.entities : int.entities
        mat = w['kind'] == 'ext' ? @m['plaster'] : @m['plaster_int']
        ww = has_l1 ? w.merge('h' => w['h'] - 0.04) : w
        build_wall(target, ops&.entities, ww, mat)
      end

      rails = b['railings'].select { |r| (r['z'] - b['levels'][lvl]['z']).abs < 0.01 }
      unless rails.empty?
        rg = group(e, 'Railings', 'External walls')
        rails.each do |r|
          line_box(rg.entities, r['axis'], r['c'], r['a'], r['b'], 0.02, r['z'] + 0.05, r['z'] + 1.0, @m['glass'])
          line_box(rg.entities, r['axis'], r['c'], r['a'], r['b'], 0.08, r['z'] + 1.0, r['z'] + r['h'], @m['bronze'])
        end
      end

      screens = b['screens'].select { |s| (s['z'] - z).abs < 0.01 }
      unless screens.empty?
        jg = group(e, 'Jaali screens', 'External walls')
        screens.each { |s| place_along(jg.entities, @lib.jaali(s['b'] - s['a'], s['h']), s['axis'], s['c'], s['a'], s['z']) }
      end

      stairs = b['stairs'].select { |s| (s['z0'] - z).abs < 0.01 }
      unless stairs.empty?
        cg = group(e, 'Stairs', 'Circulation')
        stairs.each { |s| dogleg(cg.entities, s) }
      end

      (b['pergolas'] || []).select { |p| (p['z'] - z).abs < 0.01 }.each do |p|
        Cocoversen::LandscapeBuilder.pergola(e, p, @m, @tags['Landscape'])
      end

      furn = b['furniture'].select { |f| f['level'] == lvl }
      items = furn.flat_map { |f| f['items'] }
      unless items.empty?
        fg = group(e, 'Furniture', 'Furniture')
        items.each { |it| @lib.place(fg.entities, @lib.furniture(it['name']), it['x'], it['y'], it['z'], it['rot']) }
      end
    end

    # Places a component whose local x runs along the wall line.
    def place_along(ents, definition, axis, c, start, z)
      if axis == 'x'
        @lib.place(ents, definition, start, c, z, 0)
      else
        @lib.place(ents, definition, c, start, z, 90)
      end
    end

    def build_wall(ents, op_ents, w, mat)
      axis = w['axis']
      c = w['c']
      t = w['t']
      z0 = w['z']
      z1 = z0 + w['h']
      ext = w['kind'] == 'ext' ? t / 2.0 : 0.0
      a = w['a'] - ext
      b = w['b'] + ext
      wg = ents.add_group
      wg.name = w['kind'] == 'ext' ? "Wall #{w['face']} #{w['room']}" : 'Partition'
      we = wg.entities
      cursor = a
      w['openings'].each do |o|
        o0 = o['at'] - o['width'] / 2.0
        o1 = o['at'] + o['width'] / 2.0
        line_box(we, axis, c, cursor, o0, t, z0, z1, mat) if o0 > cursor + 0.01
        line_box(we, axis, c, o0, o1, t, z0, z0 + o['sill'], mat) if o['sill'] > 0.01
        line_box(we, axis, c, o0, o1, t, z0 + o['head'], z1, mat) if o['head'] < w['h'] - 0.01
        unless o['kind'] == 'pass'
          d = @lib.opening(o['kind'], o['width'], o['head'] - o['sill'])
          place_along(op_ents, d, axis, c, o0, z0 + o['sill'])
        end
        cursor = o1
      end
      line_box(we, axis, c, cursor, b, t, z0, z1, mat) if b > cursor + 0.01
    end

    def dogleg(ents, s)
      x0, y0, x1, y1 = s['rect']
      z0 = s['z0'].to_f
      z1 = s['z1'].to_f
      risers = ((z1 - z0) / 0.175).ceil
      risers += 1 if risers.odd?
      rh = (z1 - z0) / risers
      per = risers / 2
      landing = 1.4
      run = (y1 - y0) - landing
      tread = run / per
      xm = (x0 + x1) / 2.0
      mat = @m['sandstone']
      if s['dir'] == 'S'
        per.times do |i|
          ya = y1 - i * tread
          box(ents, x0, ya - tread, z0 + i * rh, xm - 0.05, ya, z0 + (i + 1) * rh, mat)
        end
        zl = z0 + per * rh
        box(ents, x0, y0, zl - 0.2, x1, y0 + landing, zl, mat)
        per.times do |i|
          yb = y0 + landing + i * tread
          box(ents, xm + 0.05, yb, zl + i * rh, x1, yb + tread, zl + (i + 1) * rh, mat)
        end
        box(ents, xm - 0.05, y0 + landing, z0, xm + 0.05, y1, z1 + 1.0, @m['bronze'])
      else
        per.times do |i|
          ya = y0 + i * tread
          box(ents, x0, ya, z0 + i * rh, xm - 0.05, ya + tread, z0 + (i + 1) * rh, mat)
        end
        zl = z0 + per * rh
        box(ents, x0, y1 - landing, zl - 0.2, x1, y1, zl, mat)
        per.times do |i|
          yb = y1 - landing - i * tread
          box(ents, xm + 0.05, yb - tread, zl + i * rh, x1, yb, zl + (i + 1) * rh, mat)
        end
        box(ents, xm - 0.05, y0, z0, xm + 0.05, y1 - landing, z1 + 1.0, @m['bronze'])
      end
    end

    def build_columns(e, b)
      return if b['columns'].empty?
      g = group(e, 'Columns', 'Structure')
      b['columns'].each do |c|
        @lib.place(g.entities, @lib.column(c['size'], c['h']), c['x'], c['y'], c['z'])
      end
    end

    def build_roofs(e, b, rooms = [])
      return if b['roofs'].empty? && b['parapets'].empty?
      g = group(e, 'Roofs', 'Roofs')
      b['roofs'].each do |r|
        mat = @m[r['material']] || @m['terracotta']
        if r['type'] == 'hip'
          rg = g.entities.add_group
          rg.name = 'Hip roof'
          hip_roof(rg.entities, r['rect'], r['z'], r['pitch'], mat, @m['teak'])
        elsif r['type'] == 'tiered'
          rg = g.entities.add_group
          rg.name = 'Two-tier roof'
          tiered_roof(rg.entities, r, mat, @m['teak'], @m['glass'], @m['teak'])
        else
          rect_box(g.entities, r['rect'], r['z'], r['z'] + r['t'], @m['plaster'], mat)
        end
      end
      b['parapets'].each do |p|
        z0 = p['z']
        z1 = z0 + p['h']
        pe = g.entities
        pmat = @m[p['material']] || @m['plaster']
        if p['rect']
          x0, y0, x1, y1 = p['rect']
          box(pe, x0 - 0.15, y0 - 0.15, z0, x1 + 0.15, y0 + 0.1, z1, pmat)
          box(pe, x0 - 0.15, y1 - 0.1, z0, x1 + 0.15, y1 + 0.15, z1, pmat)
          box(pe, x0 - 0.15, y0 + 0.1, z0, x0 + 0.1, y1 - 0.1, z1, pmat)
          box(pe, x1 - 0.1, y0 + 0.1, z0, x1 + 0.15, y1 - 0.1, z1, pmat)
        else
          p['points'].each_cons(2) do |(xa, ya), (xb, yb)|
            if (ya - yb).abs < 1e-6
              box(pe, [xa, xb].min - 0.125, ya - 0.125, z0, [xa, xb].max + 0.125, ya + 0.125, z1, pmat)
            else
              box(pe, xa - 0.125, [ya, yb].min - 0.125, z0, xa + 0.125, [ya, yb].max + 0.125, z1, pmat)
            end
          end
        end
      end
      build_ceilings(g.entities, b, rooms)
    end

    def build_ceilings(ents, b, rooms)
      return if rooms.empty? || (!b['id'].start_with?('guest.') && b['id'] != 'dining')
      cg = ents.add_group
      cg.name = 'Ceilings'
      ce = cg.entities
      if b['id'].start_with?('guest.')
        z_ceil = b['eave'].to_f - 0.02
        rooms.select { |r| r['level'] == 'L1' && r['kind'] == 'enclosed' }.each do |r|
          x0, y0, x1, y1 = r['rect']
          face(ce, [pt(x0 + 0.08, y0 + 0.08, z_ceil), pt(x0 + 0.08, y1 - 0.08, z_ceil),
                    pt(x1 - 0.08, y1 - 0.08, z_ceil), pt(x1 - 0.08, y0 + 0.08, z_ceil)], @m['plaster_int'])
        end
      elsif b['id'] == 'dining'
        # Ground-floor dining rooms get plaster ceilings + teak rafters below the L1 slab.
        rooms.select { |r| r['level'] == 'L0' && %w[dining.add dining.specialty dining.cafe dining.lounge dining.buffet].include?(r['id']) }.each do |r|
          x0, y0, x1, y1 = r['rect']
          zc = 4.48
          face(ce, [pt(x0 + 0.08, y0 + 0.08, zc), pt(x0 + 0.08, y1 - 0.08, zc),
                    pt(x1 - 0.08, y1 - 0.08, zc), pt(x1 - 0.08, y0 + 0.08, zc)], @m['plaster_int'])
          if %w[dining.add dining.specialty].include?(r['id'])
            n = ((y1 - y0) / 3.8).round
            (1...n).each do |k|
              by = y0 + (y1 - y0) * k / n.to_f
              box(ce, x0 + 0.15, by - 0.08, zc - 0.22, x1 - 0.15, by + 0.08, zc, @m['teak'])
            end
          end
        end
        # Rooftop restaurant ceiling + timber rafters.
        rr = rooms.find { |r| r['id'] == 'roof.restaurant' }
        if rr
          x0, y0, x1, y1 = rr['rect']
          zc = 8.73
          face(ce, [pt(x0 + 0.08, y0 + 0.08, zc), pt(x0 + 0.08, y1 - 0.08, zc),
                    pt(x1 - 0.08, y1 - 0.08, zc), pt(x1 - 0.08, y0 + 0.08, zc)], @m['plaster_int'])
          n = ((y1 - y0) / 3.8).round
          (1...n).each do |k|
            by = y0 + (y1 - y0) * k / n.to_f
            box(ce, x0 + 0.15, by - 0.08, zc - 0.22, x1 - 0.15, by + 0.08, zc, @m['teak'])
          end
        end
      end
    end

    def build_extras(e, b)
      unless b['lifts'].empty?
        g = group(e, 'Lifts', 'Circulation')
        b['lifts'].each { |l| rect_box(g.entities, l['rect'], l['z0'], l['z1'], @m['steel']) }
      end
      unless b['beams'].empty?
        g = group(e, 'Portal beam', 'Structure')
        b['beams'].each { |bm| rect_box(g.entities, bm['rect'], bm['z'], bm['z'] + bm['h'], @m[bm['material']]) }
      end
      screens = b['screens'].select { |s| b['levels'].values.none? { |lv| (lv['z'] - s['z']).abs < 0.01 } }
      unless screens.empty?
        jg = group(e, 'Jaali screens', 'External walls')
        screens.each { |s| place_along(jg.entities, @lib.jaali(s['b'] - s['a'], s['h']), s['axis'], s['c'], s['a'], s['z']) }
      end
    end
  end
end
