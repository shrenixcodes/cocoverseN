# Site, vehicular and pedestrian surfaces, water, planting, lighting and
# outdoor furniture.
module Cocoversen
  class LandscapeBuilder
    include Primitives
    extend Primitives

    # Surface heights keep coplanar faces apart.
    Z = { ground: 0.0, fire: 0.012, road: 0.02, paving: 0.03, svc_path: 0.036, path: 0.04, lawn: 0.05, line: 0.045 }.freeze

    def self.pergola(ents, p, mats, tag)
      g = ents.add_group
      g.name = 'Pergola'
      g.layer = tag
      e = g.entities
      x0, y0, x1, y1 = p['rect']
      z0 = p['z'].to_f
      z1 = z0 + p['h'].to_f
      teak = mats['teak']
      [[x0, y0], [x1, y0], [x1, y1], [x0, y1]].each do |x, y|
        box(e, x - 0.1, y - 0.1, z0, x + 0.1, y + 0.1, z1, teak)
      end
      box(e, x0 - 0.3, y0 - 0.1, z1, x1 + 0.3, y0 + 0.1, z1 + 0.25, teak)
      box(e, x0 - 0.3, y1 - 0.1, z1, x1 + 0.3, y1 + 0.1, z1 + 0.25, teak)
      n = ((y1 - y0) / 0.6).floor
      n.times do |i|
        y = y0 + (y1 - y0) * (i + 0.5) / n
        box(e, x0 - 0.3, y - 0.04, z1 + 0.25, x1 + 0.3, y + 0.04, z1 + 0.4, teak)
      end
    end

    def initialize(model, mats, tags, library, log)
      @model = model
      @m = mats
      @tags = tags
      @lib = library
      @log = log
    end

    def build(parent, data)
      site = data['site']
      l = data['landscape']
      root = parent.add_group
      root.name = 'Site & landscape'
      e = root.entities

      layer_group(e, 'Ground', 'Site') do |g|
        flat(g, [-600, -600, 860, 860], -0.05, @m['context'])
        flat(g, [0, 0, site['width'], site['depth']], Z[:ground], @m['ground'])
        # Low distant Aravalli hill silhouettes beyond the northern boundary.
        [
          [-180, 380, 120, 480, 12], [-20, 410, 280, 520, 14], [180, 390, 460, 490, 11]
        ].each do |hx0, hy0, hx1, hy1, hpitch|
          hip_roof(g, [hx0, hy0, hx1, hy1], -0.05, hpitch, @m['grasscrete'], @m['context'], 0.05)
        end
      end
      layer_group(e, 'Boundary & garden walls', 'Site') do |g|
        l['walls'].each { |w| polyline_box(g, w['points'], w['t'], 0.0, w['h'], @m[w['material']] || @m['sandstone']) }
      end
      layer_group(e, 'Roads & drop-off', 'Circulation') do |g|
        l['roads'].reject { |r| r['service'] }.each { |r| flat(g, r['rect'], Z[:road], @m['asphalt']) }
      end
      layer_group(e, 'Service road & yard', 'Service areas') do |g|
        l['roads'].select { |r| r['service'] }.each { |r| flat(g, r['rect'], Z[:road], @m['concrete']) }
        l['service_paths'].each { |p| path_rects(p).each { |r| flat(g, r, Z[:svc_path], @m['concrete']) } }
      end
      layer_group(e, 'Fire tender loop', 'Circulation') do |g|
        l['fire_lanes'].each { |p| path_rects(p).each { |r| flat(g, r, Z[:fire], @m['grasscrete']) } }
      end
      layer_group(e, 'Parking', 'Circulation') do |g|
        l['parking_bays'].each do |bay|
          x0, y0, _x1, y1 = bay['rect']
          flat(g, bay['rect'], Z[:road], @m['grasscrete'])
          flat(g, [x0, y0, x0 + 0.1, y1], Z[:line], @m['line_white'])
        end
      end
      layer_group(e, 'Guest paths', 'Circulation') do |g|
        l['paths'].each { |p| path_rects(p).each { |r| flat(g, r, Z[:path], @m['sandstone']) } }
      end
      layer_group(e, 'Paving & decks', 'Landscape') do |g|
        l['paving'].each { |p| flat(g, p['rect'], Z[:paving], @m[p['material']] || @m['kota']) }
      end
      layer_group(e, 'Lawns & planting beds', 'Landscape') do |g|
        l['lawns'].each do |lw|
          mat = lw['kind'] == 'court' ? @m['lawn_court'] : @m['lawn']
          rect_box(g, lw['rect'], 0.0, Z[:lawn] + (lw['kind'] == 'court' ? 0.1 : 0.0), mat)
        end
      end
      layer_group(e, 'Hedges', 'Landscape') do |g|
        l['hedges'].each { |h| polyline_box(g, h['points'], h['w'], 0.0, h['h'], @m['hedge']) }
      end
      layer_group(e, 'Raised terraces & boardwalks', 'Landscape') do |g|
        (l['terraces'] || []).each do |t|
          rect_box(g, t['rect'], 0.0, t['h'], @m['sandstone_dark'], @m[t['material']] || @m['kota'])
        end
        (l['decks'] || []).each do |d|
          x0, y0, x1, y1 = d['rect']
          box(g, x0, y0, d['z'] - 0.12, x1, y1, d['z'], @m['teak_deck'])
          [[x0 + 0.3, y0 + 0.3], [x1 - 0.3, y0 + 0.3], [x1 - 0.3, y1 - 0.3], [x0 + 0.3, y1 - 0.3]].each do |px, py|
            box(g, px - 0.1, py - 0.1, -0.6, px + 0.1, py + 0.1, d['z'] - 0.12, @m['teak'])
          end
        end
      end
      layer_group(e, 'Gazebos', 'Landscape') do |g|
        (l['gazebos'] || []).each { |gz| gazebo(g, gz) }
      end
      layer_group(e, 'Steps & ramps', 'Circulation') do |g|
        l['steps'].each { |s| steps(g, s) }
        l['ramps'].each { |r| ramp(g, r['rect'], r['z0'], r['z1'], r['dir'], @m['sandstone']) }
      end
      layer_group(e, 'Water features', 'Water features') do |g|
        l['water'].each { |w| water(g, w) }
        l['fountains'].each { |f| fountain(g, f) }
      end
      layer_group(e, 'Reserved plots', 'Site') do |g|
        l['reserves'].each do |r|
          x0, y0, x1, y1 = r['rect']
          box(g, x0, y0, 0, x1, y0 + 0.25, 0.2, @m['sandstone_dark'])
          box(g, x0, y1 - 0.25, 0, x1, y1, 0.2, @m['sandstone_dark'])
          box(g, x0, y0, 0, x0 + 0.25, y1, 0.2, @m['sandstone_dark'])
          box(g, x1 - 0.25, y0, 0, x1, y1, 0.2, @m['sandstone_dark'])
        end
      end
      tg = add_group(e, 'Pergolas & chhatris', 'Landscape')
      l['pergolas'].each { |p| self.class.pergola(tg.entities, p, @m, @tags['Landscape']) }
      l['chhatris'].each do |c|
        @lib.place(tg.entities, @lib.chhatri(c['size'], c['plinth'] || 0.0), c['x'], c['y'], c['z'])
      end
      trees = add_group(e, 'Trees', 'Landscape')
      l['trees'].each_with_index do |t, i|
        scale = 0.85 + 0.3 * ((i * 37) % 11) / 10.0
        @lib.place(trees.entities, @lib.tree(t['type']), t['x'], t['y'], t['z'] || 0.0, (i * 47) % 360, scale)
      end
      lights = add_group(e, 'Landscape lighting', 'Lighting')
      l['lights'].each { |lt| @lib.place(lights.entities, @lib.light(lt['type']), lt['x'], lt['y'], 0.0) }
      furn = add_group(e, 'Outdoor furniture', 'Furniture')
      l['furniture'].each do |it|
        @lib.place(furn.entities, @lib.furniture(it['name']), it['x'], it['y'], it['z'], it['rot'])
      end
      @log.call("  landscape: #{l['trees'].length} trees, #{l['lights'].length} lights, " \
                "#{l['parking_bays'].length} parking bays")
      root
    end

    private

    def add_group(ents, name, tag)
      g = ents.add_group
      g.name = name
      g.layer = @tags[tag]
      g
    end

    def layer_group(ents, name, tag)
      g = add_group(ents, name, tag)
      yield g.entities
      g
    end

    def path_rects(p)
      half = p['w'] / 2.0
      p['points'].each_cons(2).map do |(xa, ya), (xb, yb)|
        if (ya - yb).abs < 1e-6
          [[xa, xb].min - half, ya - half, [xa, xb].max + half, ya + half]
        else
          [xa - half, [ya, yb].min - half, xa + half, [ya, yb].max + half]
        end
      end
    end

    def polyline_box(ents, points, t, z0, z1, mat)
      points.each_cons(2) do |(xa, ya), (xb, yb)|
        if (ya - yb).abs < 1e-6
          box(ents, [xa, xb].min - t / 2, ya - t / 2, z0, [xa, xb].max + t / 2, ya + t / 2, z1, mat)
        else
          box(ents, xa - t / 2, [ya, yb].min - t / 2, z0, xa + t / 2, [ya, yb].max + t / 2, z1, mat)
        end
      end
    end

    def steps(ents, s)
      x0, y0, x1, y1 = s['rect']
      n = ((s['z1'] - s['z0']) / 0.15).ceil
      rh = (s['z1'] - s['z0']) / n
      n.times do |i|
        case s['dir']
        when 'N'
          t = (y1 - y0) / n
          box(ents, x0, y0 + i * t, s['z0'], x1, y1, s['z0'] + (i + 1) * rh, @m['sandstone'])
        when 'S'
          t = (y1 - y0) / n
          box(ents, x0, y0, s['z0'], x1, y1 - i * t, s['z0'] + (i + 1) * rh, @m['sandstone'])
        when 'E'
          t = (x1 - x0) / n
          box(ents, x0 + i * t, y0, s['z0'], x1, y1, s['z0'] + (i + 1) * rh, @m['sandstone'])
        else
          t = (x1 - x0) / n
          box(ents, x0, y0, s['z0'], x1 - i * t, y1, s['z0'] + (i + 1) * rh, @m['sandstone'])
        end
      end
    end

    # Open timber gazebo: four posts carrying a steep pyramid roof.
    def gazebo(ents, gz)
      x0, y0, x1, y1 = gz['rect']
      z0 = gz['z'].to_f
      z1 = z0 + gz['h'].to_f
      [[x0 + 0.2, y0 + 0.2], [x1 - 0.2, y0 + 0.2], [x1 - 0.2, y1 - 0.2], [x0 + 0.2, y1 - 0.2]].each do |px, py|
        box(ents, px - 0.12, py - 0.12, z0, px + 0.12, py + 0.12, z1, @m['teak'])
      end
      box(ents, x0, y0, z1 - 0.25, x1, y0 + 0.2, z1, @m['teak'])
      box(ents, x0, y1 - 0.2, z1 - 0.25, x1, y1, z1, @m['teak'])
      box(ents, x0, y0 + 0.2, z1 - 0.25, x0 + 0.2, y1 - 0.2, z1, @m['teak'])
      box(ents, x1 - 0.2, y0 + 0.2, z1 - 0.25, x1, y1 - 0.2, z1, @m['teak'])
      sub = ents.add_group
      sub.name = 'Gazebo roof'
      hip_roof(sub.entities, [x0 - 0.8, y0 - 0.8, x1 + 0.8, y1 + 0.8], z1, gz['pitch'], @m['terracotta'], @m['teak'])
    end

    def water(ents, w)
      x0, y0, x1, y1 = w['rect']
      base = (w['z'] || 0.0).to_f
      channel = %w[channel channel_basin].include?(w['kind'])
      coping = channel ? 0.12 : 0.3
      top = channel ? 0.18 : 0.12
      mat = %w[pool infinity_trough].include?(w['kind']) ? @m['water_pool'] : @m['water']
      st = @m['sandstone']
      if w['kind'] == 'channel_basin'
        xm = (x0 + x1) / 2.0
        ym = (y0 + y1) / 2.0
        gap = 0.35
        [[x0 - coping, xm - gap], [xm + gap, x1 + coping]].each do |xa, xb|
          box(ents, xa, y0 - coping, base, xb, y0, base + top, st)
          box(ents, xa, y1, base, xb, y1 + coping, base + top, st)
        end
        [[y0, ym - gap], [ym + gap, y1]].each do |ya, yb|
          box(ents, x0 - coping, ya, base, x0, yb, base + top, st)
          box(ents, x1, ya, base, x1 + coping, yb, base + top, st)
        end
      else
        open = w['open'] || []
        box(ents, x0 - (open.include?('W') ? 0 : coping), y0 - coping, base,
            x1 + (open.include?('E') ? 0 : coping), y0, base + top, st) unless open.include?('S')
        box(ents, x0 - (open.include?('W') ? 0 : coping), y1, base,
            x1 + (open.include?('E') ? 0 : coping), y1 + coping, base + top, st) unless open.include?('N')
        box(ents, x0 - coping, y0, base, x0, y1, base + top, st) unless open.include?('W')
        box(ents, x1, y0, base, x1 + coping, y1, base + top, st) unless open.include?('E')
      end
      flat(ents, w['rect'], base + top - 0.05, mat)
      if w['kind'] == 'lotus_pond'
        [
          [157.5, 80.2, 0.42, true], [158.9, 81.3, 0.34, false], [156.8, 91.5, 0.40, true],
          [158.4, 93.2, 0.32, false], [161.2, 94.8, 0.44, true], [164.0, 95.6, 0.36, false],
          [167.5, 93.4, 0.40, true], [171.2, 95.0, 0.38, false], [173.4, 88.5, 0.42, true],
          [172.0, 81.2, 0.36, false], [168.4, 79.4, 0.44, true], [162.8, 79.8, 0.35, false],
          [174.5, 84.2, 0.38, true], [170.0, 91.8, 0.34, false]
        ].each do |lx, ly, lr, bloom|
          cylinder(ents, lx, ly, lr, base + top - 0.045, base + top - 0.03, @m['foliage_olive'], 8)
          cylinder(ents, lx, ly, 0.11, base + top - 0.03, base + top + 0.04, @m['porcelain'], 6) if bloom
        end
      end
    end

    def fountain(ents, f)
      x = f['x']
      y = f['y']
      r = f['r']
      revolve(ents, x, y, [[r + 0.3, 0.0], [r + 0.3, 0.45], [r, 0.45], [r, 0.3]], 24, @m['sandstone'])
      revolve(ents, x, y, [[r, 0.3], [0.0, 0.3]], 24, @m['water'])
      revolve(ents, x, y, [[1.2, 0.0], [1.2, 0.7], [0.0, 0.7]], 16, @m['sandstone'])
      revolve(ents, x, y, [[0.6, 0.7], [0.6, 1.3], [0.0, 1.3]], 12, @m['sandstone'])
      revolve(ents, x, y, [[0.25, 1.3], [0.12, 2.2], [0.0, 2.3]], 8, @m['water'])
    end
  end
end
