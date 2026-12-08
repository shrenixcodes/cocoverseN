# cocoverseN hill heritage resort - SketchUp model builder.
#
# Usage (SketchUp Ruby Console):
#   load 'D:/path/to/cocoverseN/sketchup/build_hotel.rb'
#   Cocoversen::HotelBuilder.build
#
# The builder reads design/layout.json (written by tools/masterplan.py) and
# creates the whole model inside a single undoable operation.

require 'json'

module Cocoversen
  ROOT = File.expand_path('..', __dir__)
  LAYOUT = File.join(ROOT, 'design', 'layout.json')
end

%w[primitives materials components architecture landscape scenes].each do |f|
  load File.join(__dir__, 'lib', "#{f}.rb")
end

module Cocoversen
  module HotelBuilder
    module_function

    # Builds the hotel into the given model. Returns a hash of statistics.
    def build(model = Sketchup.active_model, layout: LAYOUT, clear: true, log: nil)
      log ||= ->(msg) { puts msg }
      data = JSON.parse(File.read(layout))
      started = Time.now
      model.start_operation('Build cocoverseN hotel', true)
      begin
        model.entities.clear! if clear
        model.definitions.purge_unused
        mats, tags = Materials.install(model)
        library = ComponentLibrary.new(model, mats, data['catalogue'])
        log.call("Building #{data['buildings'].length} buildings ...")
        ArchitectureBuilder.new(model, mats, tags, library, log).build(model.entities, data['buildings'], data['rooms'])
        log.call('Building site and landscape ...')
        LandscapeBuilder.new(model, mats, tags, library, log).build(model.entities, data)
        Scenes.configure_model(model, data['site'])
        n_pages = Scenes.create(model, data['scenes'])
        model.commit_operation
        stats = {
          'seconds' => (Time.now - started).round(1),
          'definitions' => model.definitions.count { |d| !d.group? },
          'scenes' => n_pages,
          'tags' => model.layers.length
        }
        log.call("Done: #{stats}")
        stats
      rescue StandardError => e
        model.abort_operation
        log.call("Build failed: #{e.class}: #{e.message}")
        log.call(e.backtrace.first(12).join("\n"))
        raise
      end
    end
  end
end
