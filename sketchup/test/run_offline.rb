# Runs the real hotel builder against test/fake_sketchup.rb, checks the
# result and writes the recorded scene graph to sketchup/out/scene.json
# (consumed by tools/skp_writer.py).
#
#   ruby sketchup/test/run_offline.rb

require 'json'
require 'fileutils'
require_relative 'fake_sketchup'
load File.expand_path('../build_hotel.rb', __dir__)

module OfflineRun
  module_function

  def entities_to_h(ents, defs_index)
    {
      'faces' => ents.faces.map do |f|
        [f.material&.name, f.points.map { |p| p.to_a.map { |v| v.round(4) } }]
      end,
      'groups' => ents.groups.map do |g|
        { 'name' => g.name, 'layer' => g.layer&.name, 'entities' => entities_to_h(g.entities, defs_index) }
      end,
      'instances' => ents.instances.map do |i|
        { 'definition' => defs_index.fetch(i.definition), 'transform' => i.transformation.to_a.map { |v| v.round(6) },
          'layer' => i.layer&.name }
      end
    }
  end

  def walk(ents, path, &block)
    ents.groups.each do |g|
      yield g, path
      walk(g.entities, path + [g.name], &block)
    end
  end

  def checks(model, layout)
    errors = []
    expected = Cocoversen::Materials::TAGS
    missing = expected - model.layers.map(&:name)
    errors << "missing tags: #{missing.join(', ')}" unless missing.empty?
    unnamed = 0
    empty_groups = 0
    walk(model.entities, []) do |g, _|
      unnamed += 1 if g.name.to_s.empty?
      ge = g.entities
      empty_groups += 1 if ge.faces.empty? && ge.groups.empty? && ge.instances.empty?
    end
    errors << "#{unnamed} unnamed groups" if unnamed.positive?
    errors << "#{empty_groups} empty groups" if empty_groups.positive?
    scenes = layout['scenes']
    errors << "expected #{scenes.length} scenes, got #{model.pages.size}" if model.pages.size != scenes.length
    scenes.each do |s|
      (s['hide'] || []).each { |t| errors << "scene #{s['name']} hides unknown tag #{t}" unless model.layers[t] }
    end
    model.definitions.each do |d|
      errors << "definition #{d.name} has no geometry" if d.entities.faces.empty? && d.entities.instances.empty?
    end
    guest_beds = model.definitions.find { |d| d.name == 'Furniture - bed king' }
    errors << "expected 80 king beds, found #{guest_beds&.instance_count}" unless guest_beds&.instance_count == 80
    errors
  end
end

model = Sketchup.active_model
log_lines = []
log = ->(msg) { log_lines << msg; puts msg }
layout = JSON.parse(File.read(Cocoversen::LAYOUT))
stats = Cocoversen::HotelBuilder.build(model, log: log)

errors = OfflineRun.checks(model, layout)
defs = model.definitions.to_a
defs_index = defs.each_with_index.to_h
scene = {
  'materials' => model.materials.map do |m|
    { 'name' => m.name, 'color' => [m.color.red, m.color.green, m.color.blue], 'alpha' => m.alpha }
  end,
  'layers' => model.layers.map(&:name),
  'definitions' => defs.map { |d| { 'name' => d.name, 'entities' => OfflineRun.entities_to_h(d.entities, defs_index) } },
  'root' => OfflineRun.entities_to_h(model.entities, defs_index),
  'pages' => model.pages.map do |p|
    c = p.camera
    { 'name' => p.name, 'hidden' => p.hidden_layers, 'eye' => c.eye.to_a, 'target' => c.target.to_a,
      'up' => c.up.to_a, 'perspective' => c.perspective?, 'fov' => c.fov, 'height' => c.height }
  end,
  'shadow_info' => model.shadow_info.transform_values { |v| v.is_a?(Time) ? v.to_i : v }
}
out_dir = File.expand_path('../out', __dir__)
FileUtils.mkdir_p(out_dir)
File.write(File.join(out_dir, 'scene.json'), JSON.generate(scene))

puts "faces=#{model.stats[:faces]} groups=#{model.stats[:groups]} instances=#{model.stats[:instances]} " \
     "definitions=#{defs.length} materials=#{model.materials.length} tags=#{model.layers.length} " \
     "scenes=#{model.pages.size}"
if errors.empty?
  puts 'OFFLINE BUILD OK'
else
  puts 'OFFLINE BUILD FAILED'
  errors.each { |e| puts " - #{e}" }
  exit 1
end
