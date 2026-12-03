#!/usr/bin/python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Literal, Optional, Union

import flet as ft

RouteSource = Union[ft.Control, Callable[..., ft.Control]]
Direction = Literal["initial", "forward", "backward", "replace"]
RouteChangeCallback = Callable[["RouteChangeEvent"], Union[None, Awaitable[None]]]
GuardCallback = Callable[[str, str], Union[bool, Awaitable[bool]]]


@dataclass
class RouteChangeEvent:
    from_route: Optional[str]
    to_route: str
    direction: Direction
    source: str
    params: dict[str, Any] = field(default_factory=dict)
    previous_index: Optional[int] = None
    current_index: Optional[int] = None

    def __str__(self) -> str:
        arrow = {
            "initial": "·",
            "forward": "→",
            "backward": "←",
            "replace": "↺",
        }[self.direction]
        src = self.from_route or "(none)"
        return f"{src} {arrow} {self.to_route} [{self.source}]"


class Stacked(ft.AnimatedSwitcher):
    def __init__(
        self,
        routes: dict[str, RouteSource],
        index: Union[str, int] = 0,
        *,
        on_route_change: Optional[RouteChangeCallback] = None,
        on_before_leave: Optional[GuardCallback] = None,
        max_history: int = 50,
        cache_lazy_routes: bool = True,
        forward_transition: Optional[ft.AnimatedSwitcherTransition] = None,
        backward_transition: Optional[ft.AnimatedSwitcherTransition] = None,
        **kwargs: Any,
    ) -> None:
        if not routes:
            raise ValueError("Stacked requires at least one route.")

        self._routes: dict[str, RouteSource] = dict(routes)
        self._resolved: dict[str, ft.Control] = {}
        self._history: list[str] = []
        self._forward_stack: list[str] = []
        self._max_history = max(0, int(max_history))
        self._cache_lazy_routes = bool(cache_lazy_routes)
        self._on_route_change = on_route_change
        self._on_before_leave = on_before_leave
        self._forward_transition = forward_transition
        self._backward_transition = backward_transition

        self._index: str = self._parse_route(index)
        if self._index not in self._routes:
            raise KeyError(
                f"Initial route {self._index!r} is not registered. "
                f"Available routes: {list(self._routes)}"
            )

        kwargs.setdefault("transition", ft.AnimatedSwitcherTransition.FADE)
        kwargs.setdefault("duration", 150)
        kwargs.setdefault("reverse_duration", 50)
        kwargs.setdefault("switch_in_curve", ft.AnimationCurve.LINEAR)
        kwargs.setdefault("switch_out_curve", ft.AnimationCurve.EASE_IN_CUBIC)
        kwargs.pop("content", None)

        initial = self._resolve(self._index, {})
        super().__init__(initial, **kwargs)
        self._default_transition = self.transition

    def _parse_route(self, route: Union[str, int]) -> str:
        if isinstance(route, bool):
            raise TypeError(f"Route must be str or int, got bool ({route!r}).")
        if isinstance(route, int):
            keys = tuple(self._routes.keys())
            try:
                return keys[route]
            except IndexError:
                raise KeyError(
                    f"Route index {route} out of range "
                    f"(valid: -{len(keys)}..{len(keys) - 1})."
                ) from None
        if isinstance(route, str):
            return route
        raise TypeError(f"Route must be str or int, got {type(route).__name__}.")

    def _resolve(
        self, key: str, params: dict[str, Any], *, fresh: bool = False
    ) -> ft.Control:
        source = self._routes[key]
        if isinstance(source, ft.Control):
            return source
        if not callable(source):
            raise TypeError(
                f"Route {key!r} must be an ft.Control or a callable returning one, "
                f"got {type(source).__name__}."
            )
        if not fresh and self._cache_lazy_routes and key in self._resolved:
            return self._resolved[key]
        ctrl = source(**params) if params else source()
        if not isinstance(ctrl, ft.Control):
            raise TypeError(
                f"Route factory for {key!r} returned {type(ctrl).__name__}, "
                "expected an ft.Control."
            )
        if self._cache_lazy_routes:
            self._resolved[key] = ctrl
        return ctrl

    def _index_of(self, key: Optional[str]) -> Optional[int]:
        if key is None:
            return None
        try:
            return tuple(self._routes.keys()).index(key)
        except ValueError:
            return None

    def _push_history(self, route: str) -> None:
        if self._max_history <= 0:
            return
        self._history.append(route)
        if len(self._history) > self._max_history:
            del self._history[0]

    def _safe_update(self) -> None:
        try:
            self.update()
        except AssertionError:
            pass

    def _infer_direction(
        self, previous: Optional[str], target: str, source: str
    ) -> Direction:
        if source in ("go_next", "go_forward"):
            return "forward"
        if source in ("go_prev", "go_back"):
            return "backward"
        if previous is None:
            return "initial"
        keys = tuple(self._routes.keys())
        try:
            pi, ti = keys.index(previous), keys.index(target)
        except ValueError:
            return "replace"
        if pi == ti:
            return "replace"
        return "forward" if ti > pi else "backward"

    def _switch_prepare(
        self,
        route: Union[str, int],
        direction: Optional[Direction],
        source: str,
    ) -> tuple[str, Optional[str], Direction]:
        target = self._parse_route(route)
        if target not in self._routes:
            raise KeyError(
                f"The route {route!r} is not registered yet. "
                f"Available routes: {list(self._routes)}"
            )
        previous = self._index
        if direction is None:
            direction = self._infer_direction(previous, target, source)
        return target, previous, direction

    def _switch_commit(
        self,
        target: str,
        previous: Optional[str],
        direction: Direction,
        params: dict[str, Any],
        source: str,
        record_history: bool,
        force: bool,
    ) -> tuple[tuple[str, ft.Control], Optional[RouteChangeEvent]]:
        if target == previous and not force:
            return (target, self.content), None

        if record_history and previous is not None and target != previous:
            self._push_history(previous)
            self._forward_stack.clear()

        if direction == "forward" and self._forward_transition is not None:
            self.transition = self._forward_transition
        elif direction == "backward" and self._backward_transition is not None:
            self.transition = self._backward_transition
        elif self._default_transition is not None:
            self.transition = self._default_transition

        self._index = target
        ctrl = self._resolve(target, params, fresh=force)
        self.content = ctrl
        self._safe_update()

        event = RouteChangeEvent(
            from_route=previous,
            to_route=target,
            direction=direction,
            source=source,
            params=params,
            previous_index=self._index_of(previous),
            current_index=self._index_of(target),
        )
        return (target, ctrl), event

    def _emit_change_sync(self, event: RouteChangeEvent) -> None:
        cb = self._on_route_change
        if cb is None:
            return
        result = cb(event)
        if inspect.isawaitable(result):
            try:
                asyncio.ensure_future(result)
            except RuntimeError:
                close = getattr(result, "close", None)
                if close:
                    close()

    def switch(
        self,
        route: Union[str, int] = 0,
        *,
        params: Optional[dict[str, Any]] = None,
        source: str = "switch",
        direction: Optional[Direction] = None,
        record_history: bool = True,
        force: bool = False,
    ) -> tuple[str, ft.Control]:
        target, previous, direction = self._switch_prepare(route, direction, source)

        if (
            self._on_before_leave is not None
            and previous is not None
            and target != previous
        ):
            allowed = self._on_before_leave(previous, target)
            if inspect.isawaitable(allowed):
                close = getattr(allowed, "close", None)
                if close:
                    close()
                raise RuntimeError(
                    "Async on_before_leave guards are not supported by the sync "
                    "switch(); use switch_async() or make the guard synchronous."
                )
            if allowed is False:
                return (previous, self.content)

        result, event = self._switch_commit(
            target, previous, direction, params or {}, source, record_history, force
        )
        if event is not None:
            self._emit_change_sync(event)
        return result

    def go(self, route: Union[str, int] = 0, **kwargs: Any) -> tuple[str, ft.Control]:
        kwargs.setdefault("source", "go")
        return self.switch(route, **kwargs)

    def go_next(self, **kwargs: Any) -> Optional[tuple[str, ft.Control]]:
        keys = tuple(self._routes.keys())
        cur = keys.index(self._index)
        if cur < len(keys) - 1:
            kwargs.setdefault("source", "go_next")
            kwargs.setdefault("direction", "forward")
            return self.switch(keys[cur + 1], **kwargs)
        return None

    def go_prev(self, **kwargs: Any) -> Optional[tuple[str, ft.Control]]:
        keys = tuple(self._routes.keys())
        cur = keys.index(self._index)
        if cur > 0:
            kwargs.setdefault("source", "go_prev")
            kwargs.setdefault("direction", "backward")
            return self.switch(keys[cur - 1], **kwargs)
        return None

    def go_back(self, **kwargs: Any) -> Optional[tuple[str, ft.Control]]:
        if not self._history:
            return None
        target = self._history.pop()
        self._forward_stack.append(self._index)
        kwargs.setdefault("source", "go_back")
        kwargs.setdefault("direction", "backward")
        kwargs["record_history"] = False
        return self.switch(target, **kwargs)

    def go_forward(self, **kwargs: Any) -> Optional[tuple[str, ft.Control]]:
        if not self._forward_stack:
            return None
        target = self._forward_stack.pop()
        self._push_history(self._index)
        kwargs.setdefault("source", "go_forward")
        kwargs.setdefault("direction", "forward")
        kwargs["record_history"] = False
        return self.switch(target, **kwargs)

    async def switch_async(
        self,
        route: Union[str, int] = 0,
        *,
        params: Optional[dict[str, Any]] = None,
        source: str = "switch",
        direction: Optional[Direction] = None,
        record_history: bool = True,
        force: bool = False,
    ) -> tuple[str, ft.Control]:
        target, previous, direction = self._switch_prepare(route, direction, source)

        if (
            self._on_before_leave is not None
            and previous is not None
            and target != previous
        ):
            allowed = self._on_before_leave(previous, target)
            if inspect.isawaitable(allowed):
                allowed = await allowed
            if allowed is False:
                return (previous, self.content)

        result, event = self._switch_commit(
            target, previous, direction, params or {}, source, record_history, force
        )
        if event is not None and self._on_route_change is not None:
            cb_result = self._on_route_change(event)
            if inspect.isawaitable(cb_result):
                await cb_result
        return result

    async def go_async(
        self, route: Union[str, int] = 0, **kwargs: Any
    ) -> tuple[str, ft.Control]:
        kwargs.setdefault("source", "go")
        return await self.switch_async(route, **kwargs)

    async def go_next_async(self, **kwargs: Any) -> Optional[tuple[str, ft.Control]]:
        keys = tuple(self._routes.keys())
        cur = keys.index(self._index)
        if cur < len(keys) - 1:
            kwargs.setdefault("source", "go_next")
            kwargs.setdefault("direction", "forward")
            return await self.switch_async(keys[cur + 1], **kwargs)
        return None

    async def go_prev_async(self, **kwargs: Any) -> Optional[tuple[str, ft.Control]]:
        keys = tuple(self._routes.keys())
        cur = keys.index(self._index)
        if cur > 0:
            kwargs.setdefault("source", "go_prev")
            kwargs.setdefault("direction", "backward")
            return await self.switch_async(keys[cur - 1], **kwargs)
        return None

    async def go_back_async(self, **kwargs: Any) -> Optional[tuple[str, ft.Control]]:
        if not self._history:
            return None
        target = self._history.pop()
        self._forward_stack.append(self._index)
        kwargs.setdefault("source", "go_back")
        kwargs.setdefault("direction", "backward")
        kwargs["record_history"] = False
        return await self.switch_async(target, **kwargs)

    async def go_forward_async(self, **kwargs: Any) -> Optional[tuple[str, ft.Control]]:
        if not self._forward_stack:
            return None
        target = self._forward_stack.pop()
        self._push_history(self._index)
        kwargs.setdefault("source", "go_forward")
        kwargs.setdefault("direction", "forward")
        kwargs["record_history"] = False
        return await self.switch_async(target, **kwargs)

    def current_route(self) -> str:
        return self._index

    def current_index(self) -> int:
        return tuple(self._routes.keys()).index(self._index)

    def current_control(self) -> ft.Control:
        return self.content

    def history(self) -> tuple[str, ...]:
        return tuple(self._history)

    def forward_history(self) -> tuple[str, ...]:
        return tuple(self._forward_stack)

    def can_go_back(self) -> bool:
        return bool(self._history)

    def can_go_forward(self) -> bool:
        return bool(self._forward_stack)

    def can_go_next(self) -> bool:
        return self.current_index() < len(self._routes) - 1

    def can_go_prev(self) -> bool:
        return self.current_index() > 0

    def get_routes(self) -> dict[str, RouteSource]:
        return dict(self._routes)

    def get_route_keys(self) -> tuple[str, ...]:
        return tuple(self._routes.keys())

    def has_route(self, route: Union[str, int]) -> bool:
        try:
            return self._parse_route(route) in self._routes
        except (KeyError, TypeError):
            return False

    def get_route(
        self,
        route: Union[str, int],
        default: Optional[RouteSource] = None,
    ) -> Optional[RouteSource]:
        try:
            key = self._parse_route(route)
        except (KeyError, TypeError):
            return default
        return self._routes.get(key, default)

    def add_route(
        self,
        key: str,
        source: RouteSource,
        *,
        position: Optional[int] = None,
        switch_to: bool = False,
        **switch_kwargs: Any,
    ) -> Optional[tuple[str, ft.Control]]:
        if key in self._routes:
            raise KeyError(f"Route {key!r} already exists.")
        items = list(self._routes.items())
        if position is None:
            items.append((key, source))
        else:
            items.insert(position, (key, source))
        self._routes = dict(items)
        if switch_to:
            switch_kwargs.setdefault("source", "add_route")
            return self.switch(key, **switch_kwargs)
        return None

    def remove_route(
        self,
        key: str,
        *,
        fallback: Optional[Union[str, int]] = None,
        **switch_kwargs: Any,
    ) -> Optional[tuple[str, ft.Control]]:
        if key not in self._routes:
            raise KeyError(f"Route {key!r} does not exist.")
        if len(self._routes) == 1:
            raise ValueError("Cannot remove the last remaining route.")

        was_current = key == self._index
        del self._routes[key]
        self._resolved.pop(key, None)
        self._history = [r for r in self._history if r != key]
        self._forward_stack = [r for r in self._forward_stack if r != key]

        if not was_current:
            return None

        target = (
            self._parse_route(fallback)
            if fallback is not None
            else next(iter(self._routes))
        )
        if target not in self._routes:
            raise KeyError(f"Fallback route {fallback!r} is not registered.")
        switch_kwargs.setdefault("source", "remove_route")
        return self.switch(target, force=True, **switch_kwargs)

    def rename_route(self, old: str, new: str) -> None:
        if old not in self._routes:
            raise KeyError(f"Route {old!r} does not exist.")
        if new in self._routes:
            raise KeyError(f"Route {new!r} already exists.")
        self._routes = {(new if k == old else k): v for k, v in self._routes.items()}
        if old in self._resolved:
            self._resolved[new] = self._resolved.pop(old)
        if self._index == old:
            self._index = new
        self._history = [new if r == old else r for r in self._history]
        self._forward_stack = [new if r == old else r for r in self._forward_stack]

    def set_routes(
        self,
        routes: dict[str, RouteSource],
        *,
        fallback: Optional[Union[str, int]] = None,
        **switch_kwargs: Any,
    ) -> Optional[tuple[str, ft.Control]]:
        if not routes:
            raise ValueError("Stacked requires at least one route.")
        self._routes = dict(routes)
        self._resolved = {k: v for k, v in self._resolved.items() if k in self._routes}
        self._history = [r for r in self._history if r in self._routes]
        self._forward_stack = [r for r in self._forward_stack if r in self._routes]
        if self._index in self._routes:
            return None
        target = (
            self._parse_route(fallback)
            if fallback is not None
            else next(iter(self._routes))
        )
        if target not in self._routes:
            raise KeyError(f"Fallback route {fallback!r} is not registered.")
        switch_kwargs.setdefault("source", "set_routes")
        return self.switch(target, force=True, **switch_kwargs)

    def clear_history(self) -> None:
        self._history.clear()
        self._forward_stack.clear()

    def refresh_current(self) -> ft.Control:
        ctrl = self._resolve(self._index, {}, fresh=True)
        self.content = ctrl
        self._safe_update()
        return ctrl

    def __len__(self) -> int:
        return len(self._routes)

    def __contains__(self, route: object) -> bool:
        return self.has_route(route)  # type: ignore[arg-type]

    def __iter__(self):
        return iter(self._routes)

    def __repr__(self) -> str:
        return f"Stacked(current={self._index!r}, routes={list(self._routes)!r})"
