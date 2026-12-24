local Stack = {}
Stack.__index = Stack

function Stack.new()
  return setmetatable({ items = {} }, Stack)
end

function Stack:push(item)
  table.insert(self.items, item)
end

local function main()
  local stack = Stack.new()
  stack:push("hello")
  print(#stack.items)
end

main()
