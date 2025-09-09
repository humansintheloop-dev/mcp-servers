package com.example;

public class Foo {
    private String message;

    public Foo(String message) {
        this.message = message;
    }

    public String getMessage() {
        return message;
    }

    public void printMessage() {
        System.out.println("Foo says: " + message);
    }
}