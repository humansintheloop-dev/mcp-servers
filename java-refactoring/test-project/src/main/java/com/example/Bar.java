package com.example;

public class Bar {
    private Foo foo;

    public Bar() {
        this.foo = new Foo("Hello from Bar");
    }

    public void doSomething() {
        System.out.println("Bar is doing something...");
        foo.printMessage();
    }

    public Foo getFoo() {
        return foo;
    }

    public static void main(String[] args) {
        Bar bar = new Bar();
        bar.doSomething();
    }
}