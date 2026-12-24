package main

import (
    "fmt"
    "os"
)

const MaxDepth = 10

type Node struct {
    Name     string
    Size     int64
    Children []*Node
    Parent   *Node
    visited  bool
}

type Walker interface {
    Walk(node *Node) error
}

func (n *Node) Add(child *Node) {
    child.Parent = n
    n.Children = append(n.Children, child)
}

func (n *Node) Total() int64 {
    total := n.Size
    for _, child := range n.Children {
        total += child.Total()
    }
    return total
}

func main() {
    root := &Node{Name: "root"}
    if len(os.Args) > 1 {
        root.Name = os.Args[1]
    }
    go func() {
        fmt.Println("walking")
    }()
    fmt.Println(root.Total())
}
