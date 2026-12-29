# elixir desk.exs: one process keeps the list, and a supervisor starts it again when it dies.
defmodule Desk do
  use GenServer

  def start_link(_), do: GenServer.start_link(__MODULE__, 0, name: Desk)
  def init(taken), do: {:ok, taken}

  def handle_cast({:book, seats}, taken), do: {:noreply, taken + seats}
  def handle_call(:taken, _from, taken), do: {:reply, taken, taken}
end

{:ok, _} = Supervisor.start_link([Desk], strategy: :one_for_one)

GenServer.cast(Desk, {:book, 2})
IO.puts("taken: #{GenServer.call(Desk, :taken)}")

GenServer.cast(Desk, {:book, "two"})
Process.sleep(200)

GenServer.cast(Desk, {:book, 3})
IO.puts("taken: #{GenServer.call(Desk, :taken)}")
