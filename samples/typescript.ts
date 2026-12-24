import { readFile } from "node:fs/promises";
import {
  Logger,
  type Options,
} from "./logger";

const cache = new Map<string, User>();

export interface User {
  id: number;
  name: string;
  email?: string;
  greet(greeting: string): string;
}

export type Result<T> = { ok: true; value: T } | { ok: false };

enum Role {
  Admin,
  Member = 1,
}

export class Store {
  private users: User[] = [];
  readonly limit: number;

  constructor(limit: number) {
    this.limit = limit;
  }

  async load(path: string): Promise<void> {
    const text = await readFile(path, "utf8");
    this.users = JSON.parse(text);
    setTimeout(() => {
      console.log("loaded", this.users.length);
    }, 100);
  }

  find(id: number) {
    for (const user of this.users) {
      if (user.id === id) {
        return user;
      }
    }
    return undefined;
  }

  get size() {
    return this.users.length;
  }
}

export const sum = (a: number, b: number) => {
  return a + b;
};

function main() {
  const store = new Store(10);
  store.load("users.json").then(() => {
    console.log(store.find(1));
  });
}

main();
