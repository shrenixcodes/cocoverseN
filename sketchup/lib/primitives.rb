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

    def sphere(ents, cx, cy, cz, r, mat, squash = 1.0, segments = 12)
      steps = 7
      profile = (0..steps).map do |i|
        phi = -Math::PI / 2 + Math::PI * i / steps
        [r * Math.cos(phi), cz + r * squash * Math.sin(phi)]
      end
      profile[0][0] = 0.0
      profile[-1][0] = 0.0
      revolve(ents, cx, cy, profile, segments, mat)
    end

    # Closed hip-roof solid over rect with its soffit at z. Slopes get mat,
    # the soffit and fascia get soffit_mat.
    def hip_roof(ents, rect, z, pitch_deg, mat, soffit_mat, fascia = 0.25)
      x0, y0, x1, y1 = rect
      w = x1 - x0
      d = y1 - y0
      ze = z + fascia
      t = Math.tan(pitch_deg * Math::PI / 180.0)
      if w >= d
        rise = d / 2.0 * t
        ym = (y0 + y1) / 2.0
        ra = pt(x0 + d / 2.0, ym, ze + rise)
        rb = pt(x1 - d / 2.0, ym, ze + rise)
      else
        rise = w / 2.0 * t
        xm = (x0 + x1) / 2.0
        ra = pt(xm, y0 + w / 2.0, ze + rise)
        rb = pt(xm, y1 - w / 2.0, ze + rise)
      end
      c00, c10, c11, c01 = pt(x0, y0, ze), pt(x1, y0, ze), pt(x1, y1, ze), pt(x0, y1, ze)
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
      b00, b10, b11, b01 = pt(x0, y0, z), pt(x1, y0, z), pt(x1, y1, z), pt(x0, y1, z)
      face(ents, [b00, b01, b11, b10], soffit_mat)
      [[b00, b10, c10, c00], [b10, b11, c11, c10], [b11, b01, c01, c11], [b01, b00, c00, c01]].each do |q|
        face(ents, q, soffit_mat)
      end
      fascia + rise
    end

    # Open hip shell (outer slopes or inner vaulted ceiling, no bottom lid).
    def hip_shell(ents, rect, z, pitch_deg, mat, reverse_winding: false)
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
      polys = if pyramid
                [[c00, c10, ra], [c10, c11, ra], [c11, c01, ra], [c01, c00, ra]]
              elsif w >= d
                [[c00, c10, rb, ra], [c11, c01, ra, rb], [c10, c11, rb], [c01, c00, ra]]
              else
                [[c10, c11, rb, ra], [c01, c00, ra, rb], [c00, c10, ra], [c11, c01, rb]]
              end
      polys.each { |pts| face(ents, reverse_winding ? pts.reverse : pts, mat) }
      rise
    end

    # Two-tier roof: an open-center lower hip skirt, perimeter clerestory
    # glazing with timber mullions, tie beams, and a vaulted upper hip roof.
    def tiered_roof(ents, spec, mat, soffit_mat, glass_mat, post_mat)
      x0, y0, x1, y1 = spec['rect']
      z = spec['z'].to_f
      fascia = 0.25
      zf = z + fascia
      d = spec['inset'].to_f
      h1 = d * Math.tan(spec['pitch'] * Math::PI / 180.0)
      zi = zf + h1
      zc = zi + spec['clerestory'].to_f
      ix0, iy0, ix1, iy1 = x0 + d, y0 + d, x1 - d, y1 - d

      lower = ents.add_group
      lower.name = 'Lower roof tier'
      le = lower.entities
      b = [pt(x0, y0, z), pt(x1, y0, z), pt(x1, y1, z), pt(x0, y1, z)]
      o = [pt(x0, y0, zf), pt(x1, y0, zf), pt(x1, y1, zf), pt(x0, y1, zf)]
      bi = [pt(ix0, iy0, z), pt(ix1, iy0, z), pt(ix1, iy1, z), pt(ix0, iy1, z)]
      i = [pt(ix0, iy0, zi), pt(ix1, iy0, zi), pt(ix1, iy1, zi), pt(ix0, iy1, zi)]
      4.times do |k|
        n = (k + 1) % 4
        face(le, [o[k], o[n], i[n], i[k]], mat)
        face(le, [b[k], b[n], o[n], o[k]], soffit_mat)
        face(le, [b[k], bi[k], bi[n], b[n]], soffit_mat)
        face(le, [bi[k], bi[n], i[n], i[k]], post_mat)
      end

      band = ents.add_group
      band.name = 'Clerestory'
      be = band.entities
      # Perimeter glass bands and timber mullions.
      [[ix0, iy0, ix1, iy0, 'x'], [ix0, iy1, ix1, iy1, 'x'],
       [ix0, iy0, ix0, iy1, 'y'], [ix1, iy0, ix1, iy1, 'y']].each do |ax, ay, bx, by, axis|
        if axis == 'x'
          box(be, ax + 0.1, ay - 0.02, zi + 0.06, bx - 0.1, ay + 0.02, zc - 0.06, glass_mat)
          box(be, ax, ay - 0.08, zi, bx, ay + 0.08, zi + 0.06, post_mat)
          box(be, ax, ay - 0.08, zc - 0.06, bx, ay + 0.08, zc, post_mat)
          mulls = ((bx - ax) / 3.2).round
          (1...mulls).each do |m|
            mx = ax + (bx - ax) * m / mulls.to_f
            box(be, mx - 0.06, ay - 0.07, zi + 0.06, mx + 0.06, ay + 0.07, zc - 0.06, post_mat)
          end
        else
          box(be, ax - 0.02, ay + 0.1, zi + 0.06, ax + 0.02, by - 0.1, zc - 0.06, glass_mat)
          box(be, ax - 0.08, ay, zi, ax + 0.08, by, zi + 0.06, post_mat)
          box(be, ax - 0.08, ay, zc - 0.06, ax + 0.08, by, zc, post_mat)
          mulls = ((by - ay) / 3.2).round
          (1...mulls).each do |m|
            my = ay + (by - ay) * m / mulls.to_f
            box(be, ax - 0.07, my - 0.06, zi + 0.06, ax + 0.07, my + 0.06, zc - 0.06, post_mat)
          end
        end
      end
      [[ix0, iy0], [ix1, iy0], [ix1, iy1], [ix0, iy1]].each do |px, py|
        box(be, px - 0.14, py - 0.14, zi, px + 0.14, py + 0.14, zc, post_mat)
      end
      # Timber tie beams across the clerestory lantern.
      beams_n = 4
      (1...beams_n).each do |k|
        bx = ix0 + (ix1 - ix0) * k / beams_n.to_f
        box(be, bx - 0.12, iy0, zc - 0.24, bx + 0.12, iy1, zc, post_mat)
      end

      upper = ents.add_group
      upper.name = 'Upper roof tier'
      ue = upper.entities
      u = spec['upper_overhang'].to_f
      ux0, uy0, ux1, uy1 = ix0 - u, iy0 - u, ix1 + u, iy1 + u
      rise = hip_shell(ue, [ux0, uy0, ux1, uy1], zc + fascia, spec['upper_pitch'], mat)
      hip_shell(ue, [ix0, iy0, ix1, iy1], zc, spec['upper_pitch'], soffit_mat, reverse_winding: true)
      ub = [pt(ux0, uy0, zc), pt(ux1, uy0, zc), pt(ux1, uy1, zc), pt(ux0, uy1, zc)]
      uo = [pt(ux0, uy0, zc + fascia), pt(ux1, uy0, zc + fascia), pt(ux1, uy1, zc + fascia), pt(ux0, uy1, zc + fascia)]
      ui = [pt(ix0, iy0, zc), pt(ix1, iy0, zc), pt(ix1, iy1, zc), pt(ix0, iy1, zc)]
      4.times do |k|
        n = (k + 1) % 4
        face(ue, [ub[k], ub[n], uo[n], uo[k]], soffit_mat)
        face(ue, [ub[k], ui[k], ui[n], ub[n]], soffit_mat)
      end
      zc + fascia + rise - z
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
