# Scenes (pages), shadows and display settings.
module Cocoversen
  module Scenes
    module_function

    def configure_model(model, site)
      loc = site['location']
      si = model.shadow_info
      si['City'] = 'Aravalli foothills (assumed)'
      si['Country'] = 'India'
      si['Latitude'] = loc['lat']
      si['Longitude'] = loc['lon']
      si['TZOffset'] = loc['tz']
      si['ShadowTime'] = Time.utc(2026, 11, 15, 10, 30)
      si['DisplayShadows'] = true
      si['UseSunForAllShading'] = true
      si['Light'] = 80
      si['Dark'] = 45

      ro = model.rendering_options
      ro['DrawSilhouettes'] = true
      ro['SilhouetteWidth'] = 1
      ro['DisplayFog'] = false
      ro['EdgeColorMode'] = 0
      ro['ForegroundColor'] = Sketchup::Color.new(70, 60, 50)

      units = model.options['UnitsOptions']
      units['LengthUnit'] = 4
      units['LengthPrecision'] = 2
    end

    def create(model, scenes)
      pages = model.pages
      pages.to_a.each { |p| pages.erase(p) }
      view = model.active_view
      scenes.each do |s|
        model.layers.each { |l| l.visible = true }
        (s['hide'] || []).each do |name|
          layer = model.layers[name]
          layer.visible = false if layer
        end
        eye = Geom::Point3d.new(*s['eye'].map { |v| v.to_f.m })
        target = Geom::Point3d.new(*s['target'].map { |v| v.to_f.m })
        up = Geom::Vector3d.new(*(s['up'] || [0, 0, 1]))
        cam = Sketchup::Camera.new(eye, target, up)
        if s['ortho']
          cam.perspective = false
          cam.height = s['height'].to_f.m
        else
          cam.perspective = true
          cam.fov = s['fov'] || 50
        end
        view.camera = cam
        page = pages.add(s['name'])
        page.use_camera = true
        page.use_hidden_layers = true
        page.use_shadow_info = true
      end
      model.layers.each { |l| l.visible = true }
      pages.selected_page = pages[0] if pages.size > 0
      pages.size
    end
  end
end
