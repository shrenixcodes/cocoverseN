# A small recording stand-in for the SketchUp Ruby API.
#
# It implements only the calls the hotel builder makes, applies the same
# validation SketchUp applies to new faces (no duplicate points, planar,
# non-degenerate), and keeps the full scene graph so it can be checked and
# exported. Used by test/run_offline.rb; never loaded inside SketchUp.

INCH_PER_M = 1.0 / 0.0254

class Numeric
  def m
    to_f * INCH_PER_M
  end
end

module Geom
  class Point3d
    attr_reader :x, :y, :z

    def initialize(x = 0.0, y = 0.0, z = 0.0)
      @x = x.to_f
      @y = y.to_f
      @z = z.to_f
    end

    def to_a
      [@x, @y, @z]
    end

    def distance(other)
      Math.sqrt((x - other.x)**2 + (y - other.y)**2 + (z - other.z)**2)
    end
  end

  class Vector3d < Point3d; end

  class Transformation
    attr_reader :m

    # m is column-major, like SketchUp's Transformation#to_a.
    def initialize(m = nil)
      @m = m || [1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0]
    end

    def self.translation(v)
      new([1.0, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0, 0, v.x, v.y, v.z, 1.0])
    end

    def self.rotation(_point, axis, angle)
      raise ArgumentError, 'only Z rotations are used' unless axis.x.zero? && axis.y.zero?
      c = Math.cos(angle)
      s = Math.sin(angle)
      new([c, s, 0, 0, -s, c, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 1.0])
    end

    def self.scaling(_origin, s)
      new([s, 0, 0, 0, 0, s, 0, 0, 0, 0, s, 0, 0, 0, 0, 1.0])
    end

    def *(other)
      a = @m
      b = other.m
      out = Array.new(16, 0.0)
      4.times do |col|
        4.times do |row|
          out[col * 4 + row] = (0..3).sum { |k| a[k * 4 + row] * b[col * 4 + k] }
        end
      end
      Transformation.new(out)
    end

    def to_a
      @m.dup
    end
  end
end

ORIGIN = Geom::Point3d.new(0, 0, 0)
X_AXIS = Geom::Vector3d.new(1, 0, 0)
Y_AXIS = Geom::Vector3d.new(0, 1, 0)
Z_AXIS = Geom::Vector3d.new(0, 0, 1)

module Sketchup
  class Color
    attr_reader :red, :green, :blue

    def initialize(r, g, b)
      @red = r
      @green = g
      @blue = b
    end
  end

  class Material
    attr_reader :name
    attr_accessor :color, :alpha

    def initialize(name)
      @name = name
      @alpha = 1.0
    end
  end

  class Layer
    attr_reader :name
    attr_accessor :visible

    def initialize(name)
      @name = name
      @visible = true
    end
  end

  class NamedList
    include Enumerable

    def initialize(klass)
      @klass = klass
      @items = []
    end

    def add(name)
      item = @klass.new(name)
      @items << item
      item
    end

    def [](key)
      key.is_a?(Integer) ? @items[key] : @items.find { |i| i.name == key }
    end

    def each(&block)
      @items.each(&block)
    end

    def length
      @items.length
    end
    alias size length
  end

  class Face
    attr_reader :points
    attr_accessor :material, :back_material, :layer

    def initialize(points)
      @points = points
    end
  end

  class Entities
    attr_reader :faces, :groups, :instances

    def initialize(model)
      @model = model
      @faces = []
      @groups = []
      @instances = []
    end

    def add_face(points)
      pts = points.map { |p| Geom::Point3d.new(*p.to_a) }
      validate_face!(pts)
      f = Face.new(pts)
      @faces << f
      @model.stats[:faces] += 1
      f
    end

    def add_group
      g = Group.new(@model)
      @groups << g
      @model.stats[:groups] += 1
      g
    end

    def add_instance(definition, transformation)
      raise ArgumentError, 'definition expected' unless definition.is_a?(ComponentDefinition)
      i = ComponentInstance.new(definition, transformation)
      definition.instance_count += 1
      @instances << i
      @model.stats[:instances] += 1
      i
    end

    def clear!
      @faces.clear
      @groups.clear
      @instances.clear
    end

    private

    def validate_face!(pts)
      raise ArgumentError, 'Not enough points' if pts.length < 3
      pts.each_with_index do |p, i|
        q = pts[(i + 1) % pts.length]
        raise ArgumentError, "Duplicate points in array #{p.to_a.inspect}" if p.distance(q) < 0.001
      end
      nx = ny = nz = 0.0
      pts.each_with_index do |p, i|
        q = pts[(i + 1) % pts.length]
        nx += (p.y - q.y) * (p.z + q.z)
        ny += (p.z - q.z) * (p.x + q.x)
        nz += (p.x - q.x) * (p.y + q.y)
      end
      len = Math.sqrt(nx * nx + ny * ny + nz * nz)
      raise ArgumentError, "Points are collinear #{pts.map(&:to_a).inspect}" if len < 1e-6
      nx /= len
      ny /= len
      nz /= len
      d = nx * pts[0].x + ny * pts[0].y + nz * pts[0].z
      pts.each do |p|
        off = (nx * p.x + ny * p.y + nz * p.z - d).abs
        raise ArgumentError, "Points are not planar (#{off.round(4)} in)" if off > 0.01
      end
    end
  end

  class Group
    attr_reader :entities
    attr_accessor :name, :layer, :material

    def initialize(model)
      @entities = Entities.new(model)
      @name = ''
    end

    def transformation
      Geom::Transformation.new
    end
  end

  class ComponentDefinition
    attr_reader :name, :entities
    attr_accessor :instance_count

    def initialize(name, model)
      @name = name
      @entities = Entities.new(model)
      @instance_count = 0
    end

    def group?
      false
    end
  end

  class ComponentInstance
    attr_reader :definition, :transformation
    attr_accessor :layer, :name

    def initialize(definition, transformation)
      @definition = definition
      @transformation = transformation
    end
  end

  class DefinitionList
    include Enumerable

    def initialize(model)
      @model = model
      @defs = []
    end

    def add(name)
      base = name
      n = 1
      name = "#{base}##{n += 1}" while @defs.any? { |d| d.name == name }
      d = ComponentDefinition.new(name, @model)
      @defs << d
      d
    end

    def [](name)
      @defs.find { |d| d.name == name }
    end

    def each(&block)
      @defs.each(&block)
    end

    def purge_unused
      @defs.reject! { |d| d.instance_count.zero? }
    end
  end

  class Camera
    attr_reader :eye, :target, :up
    attr_accessor :perspective, :height, :fov

    def initialize(eye, target, up)
      @eye = eye
      @target = target
      @up = up
      @perspective = true
      @fov = 35.0
      @height = 1.0
    end

    def perspective?
      @perspective
    end
  end

  class Page
    attr_reader :name, :camera, :hidden_layers
    attr_accessor :use_camera, :use_hidden_layers, :use_shadow_info

    def initialize(name, camera, hidden_layers)
      @name = name
      @camera = camera
      @hidden_layers = hidden_layers
    end
  end

  class Pages
    include Enumerable
    attr_accessor :selected_page

    def initialize(model)
      @model = model
      @pages = []
    end

    def add(name)
      hidden = @model.layers.reject(&:visible).map(&:name)
      p = Page.new(name, @model.active_view.camera, hidden)
      @pages << p
      p
    end

    def erase(page)
      @pages.delete(page)
    end

    def each(&block)
      @pages.each(&block)
    end

    def [](i)
      @pages[i]
    end

    def size
      @pages.size
    end
  end

  class View
    attr_accessor :camera

    def refresh; end

    def write_image(*)
      true
    end
  end

  class Model
    attr_reader :entities, :definitions, :materials, :layers, :pages, :shadow_info,
                :rendering_options, :options, :active_view, :stats

    def initialize
      @stats = Hash.new(0)
      @entities = Entities.new(self)
      @definitions = DefinitionList.new(self)
      @materials = NamedList.new(Material)
      @layers = NamedList.new(Layer)
      @layers.add('Layer0')
      @active_view = View.new
      @pages = Pages.new(self)
      @shadow_info = {}
      @rendering_options = {}
      @options = Hash.new { |h, k| h[k] = {} }
      @operation = nil
    end

    def start_operation(name, _disable_ui = false)
      raise 'operation already open' if @operation
      @operation = name
    end

    def commit_operation
      raise 'no open operation' unless @operation
      @operation = nil
    end

    def abort_operation
      @operation = nil
    end
  end

  def self.active_model
    @active_model ||= Model.new
  end
end
