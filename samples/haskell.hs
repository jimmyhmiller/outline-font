module Tree where

import Data.List (foldl')

data Tree a = Leaf | Node (Tree a) a (Tree a)

class Container f where
  empty :: f a
  insert :: Ord a => a -> f a -> f a

instance Container Tree where
  empty = Leaf
  insert x Leaf = Node Leaf x Leaf
  insert x tree@(Node left y right)
    | x < y = Node (insert x left) y right
    | otherwise = tree

fromList :: Ord a => [a] -> Tree a
fromList = foldl' (flip insert) empty
