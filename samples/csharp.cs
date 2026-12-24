using System;
using System.Collections.Generic;

namespace Shop.Orders;

[Serializable]
public record Item(string Name, decimal Price);

public class Order
{
    private readonly List<Item> _items = new();

    public decimal Total { get; private set; }

    public void Add(Item item)
    {
        _items.Add(item);
        Total += item.Price;
    }

    public override string ToString()
    {
        if (_items.Count == 0)
        {
            return "empty";
        }
        return $"{_items.Count} items";
    }
}
