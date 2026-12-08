# Low-level geometry helpers. All inputs are metres; SketchUp stores inches,
# so every coordinate goes through #pt.
module Cocoversen
  module Primitives
    module_function

    def pt(x, y, z = 0.0)
      Geom::Point3d.new(x.to_f.m, y.to_f.m, z.to_f.m)
    end

    # Adds a face and paints both sides so orientation never shows.
    def face(ents, points, mat = nil)
      f = ents.add_face(points)
      return nil unless f
      if mat
        f.material = mat
        f.back_material = mat
      end
      f
    end

    # Axis-aligned box from (x0, y0, z0) to (x1, y1, z1).
    def box(ents, x0, y0, z0, x1, y1, z1, mat = nil, top_mat = nil)
      x0, x1 = [x0, x1].minmax
      y0, y1 = [y0, y1].minmax
      z0, z1 = [z0, z1].minmax
      return if (x1 - x0) < 0.002 || (y1 - y0) < 0.002 || (z1 - z0) < 0.002
      p = ->(x, y, z) { pt(x, y, z) }
      face(ents, [p[x0, y0, z0], p[x0, y1, z0], p[x1, y1, z0], p[x1, y0, z0]], mat)
      face(ents, [p[x0, y0, z1], p[x1, y0, z1], p[x1, y1, z1], p[x0, y1, z1]], top_mat || mat)
      face(ents, [p[x0, y0, z0], p[x1, y0, z0], p[x1, y0, z1], p[x0, y0, z1]], mat)
      face(ents, [p[x1, y0, z0], p[x1, y1, z0], p[x1, y1, z1], p[x1, y0, z1]], mat)
      face(ents, [p[x1, y1, z0], p[x0, y1, z0], p[x0, y1, z1], p[x1, y1, z1]], mat)
      face(ents, [p[x0, y1, z0], p[x0, y0, z0], p[x0, y0, z1], p[x0, y1, z1]], mat)
    end

    def rect_box(ents, rect, z0, z1, mat = nil, top_mat = nil)
      box(ents, rect[0], rect[1], z0, rect[2], rect[3], z1, mat, top_mat)
    end

    # Flat horizontal rectangle (used for ground surfaces).
    def flat(ents, rect, z, mat)
      x0, y0, x1, y1 = rect
      face(ents, [pt(x0, y0, z), pt(x1, y0, z), pt(x1, y1, z), pt(x0, y1, z)], mat)
    end

    # Box along a wall line. axis "x" runs along x at y = c.
    def line_box(ents, axis, c, a, b, t, z0, z1, mat)
      if axis == 'x'
        box(ents, a, c - t / 2.0, z0, b, c + t / 2.0, z1, mat)
      else
        box(ents, c - t / 2.0, a, z0, c + t / 2.0, b, z1, mat)
      end
    end

    # Surface of revolution around a vertical axis at (cx, cy).
    # profile: [[radius, z], ...] from bottom to top.
    def revolve(ents, cx, cy, profile, segments, mat)
      rings = profile.map do |r, z|
        (0...segments).map do |i|
          a = 2 * Math::PI * i / segments
          pt(cx + r * Math.cos(a), cy + r * Math.sin(a), z)
        end
      end
      profile.each_cons(2).with_index do |((r0, _), (r1, _)), k|
        a_ring, b_ring = rings[k], rings[k + 1]
        segments.times do |i|
          j = (i + 1) % segments
          if r0 < 1e-4
            face(ents, [a_ring[0], b_ring[i], b_ring[j]], mat)
          elsif r1 < 1e-4
            face(ents, [a_ring[i], a_ring[j], b_ring[0]], mat)
          else
            face(ents, [a_ring[i], a_ring[j], b_ring[j], b_ring[i]], mat)
          end
        end
      end
      face(ents, rings.first.reverse, mat) if profile.first[0] > 1e-4
      face(ents, rings.last, mat) if profile.last[0] > 1e-4
    end

    def cylinder(ents, cx, cy, r, z0, z1, mat, segments = 12)
      revolve(ents, cx, cy, [[r, z0], [r, z1]], segments, mat)
    end

    def sphere(ents, cx, cy, cz, r, mat, squash = 1.0, segments = 10)
      steps = 6
      profile = (0..steps).map do |i|
        phi = -Math::PI / 2 + Math::PI * i / steps
        [r * Math.cos(phi), cz + r * squash * Math.sin(phi)]
      end
      profile[0][0] = 0.0
      profile[-1][0] = 0.0
      revolve(ents, cx, cy, profile, segments, mat)
    end

    # Closed hip-roof solid over rect with its eave at z. Slopes get mat,
    # the soffit and fascia get soffit_mat.
    def hip_roof(ents, rect, z, pitch_deg, mat, soffit_mat, fascia = 0.25)
      x0, y0, x1, y1 = rect
      w = x1 - x0
      d = y1 - y0
      t = Math.tan(pitch_deg * Math::PI / 180.0)
      if w >= d
        rise = d / 2.0 * t
        ym = (y0 + y1) / 2.0
        ra = pt(x0 + d / 2.0, ym, z + rise)
        rb = pt(x1 - d / 2.0, ym, z + rise)
      else
        rise = w / 2.0 * t
        xm = (x0 + x1) / 2.0
        ra = pt(xm, y0 + w / 2.0, z + rise)
        rb = pt(xm, y1 - w / 2.0, z + rise)
      end
      c00, c10, c11, c01 = pt(x0, y0, z), pt(x1, y0, z), pt(x1, y1, z), pt(x0, y1, z)
      pyramid = ra.distance(rb) < 0.01.m
      if w >= d
        if pyramid
          [[c00, c10], [c10, c11], [c11, c01], [c01, c00]].each { |a, b| face(ents, [a, b, ra], mat) }
        else
          face(ents, [c00, c10, rb, ra], mat)
          face(ents, [c11, c01, ra, rb], mat)
          face(ents, [c10, c11, rb], mat)
          face(ents, [c01, c00, ra], mat)
        end
      elsif pyramid
        [[c00, c10], [c10, c11], [c11, c01], [c01, c00]].each { |a, b| face(ents, [a, b, ra], mat) }
      else
        face(ents, [c10, c11, rb, ra], mat)
        face(ents, [c01, c00, ra, rb], mat)
        face(ents, [c00, c10, ra], mat)
        face(ents, [c11, c01, rb], mat)
      end
      zb = z - fascia
      b00, b10, b11, b01 = pt(x0, y0, zb), pt(x1, y0, zb), pt(x1, y1, zb), pt(x0, y1, zb)
      face(ents, [b00, b01, b11, b10], soffit_mat)
      [[b00, b10, c10, c00], [b10, b11, c11, c10], [b11, b01, c01, c11], [b01, b00, c00, c01]].each do |q|
        face(ents, q, soffit_mat)
      end
      rise
    end

    # Two-tier roof: a lower hipped skirt, a band of clerestory glazing and a
    # raised upper hip, as on the pavilions in the reference image.
    # Returns the ridge height above z.
    def tiered_roof(ents, spec, mat, soffit_mat, glass_mat, post_mat)
      x0, y0, x1, y1 = spec['rect']
      z = spec['z'].to_f
      d = spec['inset'].to_f
      h1 = d * Math.tan(spec['pitch'] * Math::PI / 180.0)
      zc = z + h1 + spec['clerestory'].to_f
      lower = ents.add_group
      lower.name = 'Lower roof tier'
      le = lower.entities
      o = [pt(x0, y0, z), pt(x1, y0, z), pt(x1, y1, z), pt(x0, y1, z)]
      i = [pt(x0 + d, y0 + d, z + h1), pt(x1 - d, y0 + d, z + h1), pt(x1 - d, y1 - d, z + h1), pt(x0 + d, y1 - d, z + h1)]
      4.times { |k| face(le, [o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k]], mat) }
      face(le, i, soffit_mat)
      zb = z - 0.25
      b = [pt(x0, y0, zb), pt(x1, y0, zb), pt(x1, y1, zb), pt(x0, y1, zb)]
      face(le, b.reverse, soffit_mat)
      4.times { |k| face(le, [b[k], b[(k + 1) % 4], o[(k + 1) % 4], o[k]], soffit_mat) }

      band = ents.add_group
      band.name = 'Clerestory'
      be = band.entities
      inner = [x0 + d, y0 + d, x1 - d, y1 - d]
      box(be, inner[0] + 0.15, inner[1] + 0.15, z + h1, inner[2] - 0.15, inner[3] - 0.15, zc, glass_mat)
      [[inner[0], inner[1]], [inner[2], inner[1]], [inner[2], inner[3]], [inner[0], inner[3]]].each do |px, py|
        box(be, px - 0.15, py - 0.15, z + h1, px + 0.15, py + 0.15, zc, post_mat)
      end

      upper = ents.add_group
      upper.name = 'Upper roof tier'
      u = spec['upper_overhang'].to_f
      rise = hip_roof(upper.entities, [inner[0] - u, inner[1] - u, inner[2] + u, inner[3] + u], zc,
                      spec['upper_pitch'], mat, soffit_mat)
      zc + rise - z
    end

    # Solid ramp rising toward dir (N/S/E/W).
    def ramp(ents, rect, z0, z1, dir, mat)
      x0, y0, x1, y1 = rect
      h = ->(x, y) do
        case dir
        when 'N' then z0 + (z1 - z0) * (y - y0) / (y1 - y0)
        when 'S' then z0 + (z1 - z0) * (y1 - y) / (y1 - y0)
        when 'E' then z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        else z0 + (z1 - z0) * (x1 - x) / (x1 - x0)
        end
      end
      corners = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
      top = corners.map { |x, y| pt(x, y, h.call(x, y)) }
      bottom = corners.map { |x, y| pt(x, y, z0) }
      face(ents, top, mat)
      face(ents, bottom.reverse, mat)
      4.times do |i|
        j = (i + 1) % 4
        quad = [bottom[i], bottom[j], top[j], top[i]].uniq { |p| p.to_a.map { |v| v.round(3) } }
        face(ents, quad, mat) if quad.length >= 3
      end
    end
  end
end
