<?php

namespace App\Models;

use App\Database;

final class Post
{
    public string $title;
    private array $tags = [];

    public function __construct(string $title)
    {
        $this->title = $title;
    }

    public static function find(int $id): ?Post
    {
        $row = Database::first("posts", $id);
        if ($row === null) {
            return null;
        }
        return new Post($row["title"]);
    }
}

function slug(string $text): string
{
    return strtolower(str_replace(" ", "-", $text));
}
