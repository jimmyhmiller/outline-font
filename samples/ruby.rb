require "json"

module Garden
  class Plant
    attr_reader :name, :height

    def initialize(name)
      @name = name
      @height = 0
    end

    def grow(days)
      days.times do |day|
        @height += day
      end
      self
    end

    def to_s
      "#{name} (#{height}cm)"
    end
  end
end

fern = Garden::Plant.new("fern")
puts fern.grow(3)
