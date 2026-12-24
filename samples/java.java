package com.example.shapes;

import java.util.List;

/** Something with an area. */
public interface Shape {
    double area();
    String name();
}

@Deprecated
public final class Circle implements Shape {
    private static final double TAU = 6.283;
    private final double radius;

    public Circle(double radius) {
        this.radius = radius;
    }

    @Override
    public double area() {
        double squared = radius * radius;
        return squared * TAU / 2;
    }

    String describe(List<String> notes) {
        for (String note : notes) {
            if (note.isEmpty()) {
                throw new IllegalArgumentException("empty");
            }
        }
        return String.join(", ", notes);
    }
}

enum Color {
    RED,
    GREEN,
}
