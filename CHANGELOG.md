# CHANGELOG

## v2.0.0

**Breaking rewrite — see migration notes below.**

- Added: `RouteChangeEvent` dataclass dispatched to `on_route_change` with `from_route`, `to_route`, `direction`, `source`, `params`, `previous_index`, `current_index`
- Breaking: `on_route_change` now receives a `RouteChangeEvent` instead of `(route, *args, **kwargs)`; `*args`/`**kwargs` forwarding removed
- Added: browser-style history — `go_back`, `go_forward`, `history`, `forward_history`, `can_go_back`, `can_go_forward`, `clear_history`, `max_history` (default `50`)
- Breaking: `go_back` is now a *history pop*, not an alias for `go_prev` (use `go_prev` for route-order navigation)
- Added: async API — `switch_async`, `go_async`, `go_next_async`, `go_prev_async`, `go_back_async`, `go_forward_async`
- Added: navigation guards — `on_before_leave(from_route, to_route) -> bool`; returning `False` vetoes navigation; async guards supported via the `*_async` methods (sync methods raise `RuntimeError`)
- Added: lazy routes — route values may be `ft.Control` or a factory `Callable[..., ft.Control]`; factories receive `**params` from `switch(..., params=...)`
- Added: `cache_lazy_routes` (default `True`) plus `force=True` to bypass cache for a single switch
- Added: direction-aware transitions — `forward_transition` and `backward_transition`; direction inferred from source or route indices, overridable via `direction=`
- Added: full introspection — `current_index`, `can_go_next`, `can_go_prev`, `has_route`, `get_route_keys`, `__len__`, `__contains__`, `__iter__`, `__repr__`
- Added: dynamic route mutation — `add_route`, `remove_route`, `rename_route`; `set_routes` now auto-navigates to `fallback` if the current route is removed
- Added: `refresh_current` to re-resolve the current route (fresh factory call) and re-render
- Fixed: `switch` / `go_*` return values consistently typed as `Tuple[str, ft.Control]`; navigation methods return `None` when there is nowhere to go
- Fixed: int-index parsing is done once per call and out-of-range indices raise a descriptive `KeyError`
- Breaking: initial unknown route now raises `KeyError` at construction instead of silently setting `content=None`
- Breaking: `current_control()` returns the *resolved* control (from a factory if applicable), not the raw entry in `routes`
- Breaking: `bool` is rejected as a route (`TypeError`), since `bool` is an `int` subclass and would silently collide with index `0`/`1`
- Removed: silent fallback when a route is missing on `switch` — now raises `KeyError` with the available routes listed

### Migration from v1.2.0

- `on_route_change=lambda route, *a, **k: ...` → `on_route_change=lambda event: event.to_route`
- `stacked.go_back()` used to mean "route-order previous"; use `stacked.go_prev()` for that, or keep `go_back()` for browser-style history
- Route values may remain `ft.Control` instances (no change needed), but if you pass callables they are now treated as factories
- If you relied on `switch("missing")` silently setting `content=None`, catch the new `KeyError` or guard with `has_route("missing")`

## v1.2.0

- Changed: `cur_control` method has been renamed to `current_control`
- Changed: `cur_route` method has been renamed to `current_route`
- Changed: `switch` KeyError exception message
- Removed: `cur_page` doesn't match with the real meaning of the widget work!!
- Added: adding `None` return type hint of `go_next`, `go_prev`, and their instances

## v1.1.0

- Added: `go_back` alias method
- Removed: built-in exception handler on call `on_route_change` callback method
- Fixed: `get` method
- Changed: `switch` method and the instance methods return `Tuple[str, ft.Control]` instead of `ft.Control`

## v1.0.4

- Added: `*args` and `**kwargs` to the `switch` method to pass them into `on_route_change`

## v1.0.3

- Added: `on_route_change` argument
- Updated: Bug Fix
- Updated: Code Improvement

## v1.0.2

- Changed: the argument `pages` has been renamed to `routes`
- Changed: `cur_page` method has been renamed to `cur_control`