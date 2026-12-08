# Batch build: generates the model, saves the .skp, exports one image per
# scene and closes SketchUp. Launch with:
#
#   SketchUp.exe -RubyStartup "D:\path\to\cocoverseN\sketchup\run_headless.rb"
#
# Progress and errors are written to sketchup/out/build.log.

require 'fileutils'

module Cocoversen
  module Batch
    HERE = File.expand_path(__dir__)
    OUT_DIR = File.join(HERE, 'out')
    MODEL_DIR = File.join(File.expand_path('..', HERE), 'model')
    RENDER_DIR = File.join(File.expand_path('..', HERE), 'renders')

    module_function

    def run
      FileUtils.mkdir_p([OUT_DIR, MODEL_DIR, RENDER_DIR])
      log_path = File.join(OUT_DIR, 'build.log')
      File.open(log_path, 'w') do |io|
        log = ->(msg) { io.puts("[#{Time.now.strftime('%H:%M:%S')}] #{msg}"); io.flush }
        begin
          load File.join(HERE, 'build_hotel.rb')
          model = Sketchup.active_model
          HotelBuilder.build(model, log: log)
          export_scenes(model, log)
          path = File.join(MODEL_DIR, 'cocoversen_hotel.skp')
          ok = model.save(path)
          log.call("Saved #{path}: #{ok}")
          log.call('FINISHED')
        rescue Exception => e # rubocop:disable Lint/RescueException
          log.call("FAILED #{e.class}: #{e.message}")
          log.call(e.backtrace.first(20).join("\n"))
        end
      end
      Sketchup.quit if ENV['COCOVERSEN_KEEP_OPEN'].nil?
    end

    def export_scenes(model, log)
      model.options['PageOptions']['ShowTransition'] = false
      view = model.active_view
      model.pages.each_with_index do |page, i|
        model.pages.selected_page = page
        view.camera = page.camera
        view.refresh
        slug = page.name.downcase.gsub(/[^a-z0-9]+/, '-').gsub(/^-|-$/, '')
        file = File.join(RENDER_DIR, format('%s.png', slug))
        ok = view.write_image(filename: file, width: 1920, height: 1080, antialias: true, transparent: false)
        log.call("Exported #{File.basename(file)}: #{ok}")
      end
      model.pages.selected_page = model.pages[0]
    end
  end
end

UI.start_timer(3, false) { Cocoversen::Batch.run }
