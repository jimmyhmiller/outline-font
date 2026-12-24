defmodule Counter do
  use GenServer

  @limit 100

  def start_link(initial) do
    GenServer.start_link(__MODULE__, initial)
  end

  @impl true
  def handle_call(:next, _from, count) do
    {:reply, count, min(count + 1, @limit)}
  end

  defp reset(_count), do: 0
end
