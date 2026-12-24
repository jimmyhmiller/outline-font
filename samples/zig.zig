const std = @import("std");

const Point = struct {
    x: f32,
    y: f32,

    pub fn length(self: Point) f32 {
        return @sqrt(self.x * self.x + self.y * self.y);
    }
};

pub fn main() !void {
    const point = Point{ .x = 3, .y = 4 };
    std.debug.print("{d}\n", .{point.length()});
}
