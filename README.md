# Flet Stacked v2.0.0

`Stacked` is a custom Flet control for managing multiple routes with smooth, animated transitions. Navigate by key or index, walk route order (`go_next`/`go_prev`), or use browser-style history (`go_back`/`go_forward`). Routes can be plain controls or lazy factories, navigation can be vetoed by async guards, and transitions can differ by direction — all backed by `ft.AnimatedSwitcher`.

## Features

- **Smooth transitions** — every switch is animated by `ft.AnimatedSwitcher`; duration, curve and transition type are fully customizable per instance.
- **Direction-aware animation** — use one transition for forward navigation (`SCALE`, `SLIDE`, …) and another for going back (`FADE`, …); `Stacked` picks the right one automatically.
- **Flexible navigation** — switch by key or index, walk route order with `go_next` / `go_prev`, or use **browser-style history** with `go_back` / `go_forward` and a configurable `max_history`.
- **Lazy routes with params** — register a zero-arg factory (or a factory that accepts `**params`) instead of an eager control. Pass `params={"user_id": 42}` to `switch()` and the factory receives them.
- **Async guards** — an `on_before_leave(from_route, to_route)` callback can veto navigation. If it's `async`, use the `*_async` navigation methods (the sync ones raise a clear `RuntimeError`).
- **Rich route events** — `on_route_change` receives a `RouteChangeEvent` with `from_route`, `to_route`, `direction`, `source`, `params`, and previous/current indices.
- **Dynamic routes** — `add_route`, `remove_route`, `rename_route`, and `set_routes` keep history and the current route consistent.
- **Full async API** — `switch_async`, `go_async`, `go_next_async`, `go_prev_async`, `go_back_async`, `go_forward_async`.
- **Rich introspection** — `current_route`, `current_control`, `history`, `forward_history`, `can_go_back`, `can_go_forward`, `can_go_next`, `can_go_prev`, `has_route`, `get_route_keys`, plus `len()`, `in`, and iteration support.

## Installation

### Install from the source
```bash
pip install git+https://github.com/osamalzabidi/flet-stacked.git
```

### Install from PyPi
```bash
pip install flet-stacked
```

Requires Python **3.12+** and **Flet 1.1+**.

## Quick start

```python
import flet as ft
from flet_stacked import Stacked


def main(page: ft.Page):
    page.title = "Flet Stacked"

    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.window.width = page.window.height = 600

    routes = {
        "home": ft.Text("Home Page", size=30),
        "about": ft.Text("About Page", size=30),
        "contact": ft.Text("Contact Page", size=30),
    }

    stacked = Stacked(
        routes,
        index="home",
        on_route_change=lambda event: print(event),   # "home → about [switch]"
    )

    page.add(
        stacked,
        ft.Row(
            [
                ft.Button("About", on_click=lambda e: stacked.switch("about")),
                ft.Button("Next", on_click=lambda e: stacked.go_next()),
                ft.Button("Prev", on_click=lambda e: stacked.go_prev()),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        ),
    )


if __name__ == "__main__":
    ft.run(main)
```

## Output of the above code

![Example 2](media/screenshot.gif)

## Advanced features

### Browser-style history

```python
back    = ft.IconButton(ft.Icons.ARROW_BACK,    disabled=True)
forward = ft.IconButton(ft.Icons.ARROW_FORWARD, disabled=True)

stacked = Stacked(routes, index="home", max_history=30)

def on_change(event):
    back.disabled    = not stacked.can_go_back()
    forward.disabled = not stacked.can_go_forward()
    page.update()

back.on_click    = lambda e: page.run_task(stacked.go_back_async)
forward.on_click = lambda e: page.run_task(stacked.go_forward_async)
```

`go_back()` pops the bounded `_history` stack; `go_forward()` re-applies routes you walked away from. Call `clear_history()` to reset both stacks.

### Lazy routes with parameters

```python
def user_page(user_id: int = 0, **_):
    return ft.Column([ft.Text(f"User #{user_id}", size=28)])

stacked = Stacked(
    {"home": ft.Text("Home", size=30), "user": user_page},
    index="home",
    cache_lazy_routes=False,   # fresh control per visit
)

page.run_task(stacked.switch_async, "user", params={"user_id": 42})
```

With `cache_lazy_routes=True` (the default), factory-produced controls are cached, so returning to a route restores the same instance and its state. Set `force=True` on `switch` to bypass the cache for a single call.

### Async guards

```python
async def guard(from_route: str, to_route: str) -> bool:
    if from_route == "editor" and editor_is_dirty():
        return await confirm_discard()
    return True

stacked = Stacked(routes, index="home", on_before_leave=guard)

# All navigation must go through the async API:
page.run_task(stacked.switch_async, "settings")
page.run_task(stacked.go_back_async)
```

Returning `False` from the guard cancels navigation and leaves the current route untouched. Sync `def` guards work with both APIs; `async def` guards require the `*_async` methods.

### Direction-aware transitions

```python
stacked = Stacked(
    routes,
    index="home",
    forward_transition=ft.AnimatedSwitcherTransition.SCALE,   # go_next / go_forward
    backward_transition=ft.AnimatedSwitcherTransition.FADE,   # go_prev / go_back
)
```

`Stacked` infers direction from the source (`go_next`, `go_back`, …) or from the positional indices of the routes. Pass `direction="forward" | "backward" | "replace"` explicitly to override.

### Rich route events

```python
from flet_stacked import RouteChangeEvent

def on_change(event: RouteChangeEvent):
    print(
        f"{event.from_route!r} -> {event.to_route!r} "
        f"dir={event.direction} source={event.source} "
        f"params={event.params}"
    )
```

`RouteChangeEvent` fields:

| Field | Type | Description |
|---|---|---|
| `from_route` | `str \| None` | Previous route name (`None` on first render). |
| `to_route` | `str` | Route being navigated to. |
| `direction` | `"initial" \| "forward" \| "backward" \| "replace"` | Inferred or explicit direction. |
| `source` | `str` | One of `"switch"`, `"go"`, `"go_next"`, `"go_prev"`, `"go_back"`, `"go_forward"`, `"add_route"`, `"remove_route"`, `"set_routes"`. |
| `params` | `dict` | Passed through from `switch(..., params=...)`. |
| `previous_index` | `int \| None` | Index of `from_route`. |
| `current_index` | `int \| None` | Index of `to_route`. |

### Dynamic routes

```python
stacked.add_route("new_tab", factory, switch_to=True)
stacked.rename_route("new_tab", "renamed_tab")
stacked.remove_route("renamed_tab", fallback="home")
stacked.set_routes({...}, fallback="home")
```

All four keep `_history`, `_forward_stack`, the resolved cache, and the current route consistent — if the current route is removed, `Stacked` switches to `fallback` (or the first remaining route) automatically.

## Examples

| Example | What it shows |
|---|---|
| [`examples/package_browser.py`](examples/package_browser.py) | Grid → detail navigation with `switch_async(params=...)`, direction-aware transitions, and a header driven by `RouteChangeEvent`. |
| [`examples/flip_card.py`](examples/flip_card.py) | Visa / Mastercard / Amex cards that flip on tap — each card wraps a small `Stacked` whose face is swapped at the 90° point of the flip animation. |
| [`examples/guarded_form.py`](examples/guarded_form.py) | Unsaved-changes confirmation dialog wired through an async `on_before_leave` guard. |
| [`examples/dynamic_tabs.py`](examples/dynamic_tabs.py) | Add / close tabs with `add_route` and `remove_route`. |

## API reference

### `Stacked(routes, index=0, *, ...)`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `routes` | `dict[str, ft.Control \| Callable]` | — | Route name → control or factory. |
| `index` | `str \| int` | `0` | Initial route (name or positional int). |
| `on_route_change` | `Callable[[RouteChangeEvent], ...]` | `None` | Called after every successful transition. May be async. |
| `on_before_leave` | `Callable[[str, str], bool \| Awaitable[bool]]` | `None` | Guard: return `False` to veto. |
| `max_history` | `int` | `50` | Bounded history for `go_back`. `0` disables history. |
| `cache_lazy_routes` | `bool` | `True` | Cache factory-produced controls. |
| `forward_transition` | `ft.AnimatedSwitcherTransition \| None` | `None` | Used for `go_next` / `go_forward`. |
| `backward_transition` | `ft.AnimatedSwitcherTransition \| None` | `None` | Used for `go_prev` / `go_back`. |
| `**kwargs` | | | Forwarded to `ft.AnimatedSwitcher`. Defaults: `FADE`, 150 ms in, 50 ms out, `LINEAR` / `EASE_IN_CUBIC` curves. |

### Navigation

| Method | Sync / Async | Returns |
|---|---|---|
| `switch(route, *, params=None, source="switch", direction=None, record_history=True, force=False)` | sync | `(name, control)` |
| `switch_async(...)` | async | `(name, control)` |
| `go(route, **kw)` / `go_async(route, **kw)` | both | `(name, control)` |
| `go_next(**kw)` / `go_next_async(**kw)` | both | `(name, control) \| None` |
| `go_prev(**kw)` / `go_prev_async(**kw)` | both | `(name, control) \| None` |
| `go_back(**kw)` / `go_back_async(**kw)` | both | `(name, control) \| None` |
| `go_forward(**kw)` / `go_forward_async(**kw)` | both | `(name, control) \| None` |

### Introspection

| Method | Returns |
|---|---|
| `current_route()` | `str` |
| `current_index()` | `int` |
| `current_control()` | `ft.Control` |
| `history()` | `tuple[str, ...]` |
| `forward_history()` | `tuple[str, ...]` |
| `can_go_back()` / `can_go_forward()` | `bool` |
| `can_go_next()` / `can_go_prev()` | `bool` |
| `has_route(route)` | `bool` |
| `get_route_keys()` | `tuple[str, ...]` |
| `get_routes()` | `dict[str, RouteSource]` |
| `get_route(route, default=None)` | `RouteSource \| None` |
| `len(stacked)`, `route in stacked`, `for r in stacked` | — |

### Mutation

| Method | Description |
|---|---|
| `add_route(key, source, *, position=None, switch_to=False)` | Register a new route, optionally switching to it. |
| `remove_route(key, *, fallback=None)` | Remove a route; navigates to `fallback` if it was current. |
| `rename_route(old, new)` | Rename in place, preserving history and current route. |
| `set_routes(routes, *, fallback=None)` | Replace the route table; navigates to `fallback` if the current route disappears. |
| `clear_history()` | Clear both history and forward stacks. |
| `refresh_current()` | Re-resolve the current route (fresh factory call) and re-render. |

## Migrating from v1.2.0

1. **`on_route_change` signature changed.** It now receives a `RouteChangeEvent` instead of `(route, *args, **kwargs)`:

   ```python
   # before
   on_route_change=lambda route, *a, **k: print(route)
   # after
   on_route_change=lambda event: print(event.to_route)
   ```

2. **`go_back()` is now history pop**, not an alias for `go_prev()`. Use `go_prev()` for route-order navigation.
3. **`current_control()` returns the resolved control** (from a factory if applicable), not the raw entry in `routes`.
4. **Unknown routes raise `KeyError`** at construction and on `switch`, rather than silently setting `content=None`.
5. **`set_routes` auto-navigates** to `fallback` (or the first route) when the current route is removed, keeping the switcher consistent.

## Contributing

Pull requests and suggestions are welcome! Open an issue first to discuss any major changes.

## License

Apache-2.0