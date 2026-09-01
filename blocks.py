"""Small reusable layout pieces, so pages describe content rather than markup."""

from __future__ import annotations

from dash import html


def stat(label: str, value: str, sub: str = "") -> html.Div:
    """A single headline figure with its label."""
    children = [html.Div(label, className="label"), html.Div(value, className="value")]
    if sub:
        children.append(html.Div(sub, className="sub"))
    return html.Div(className="kpi", children=children)


def panel(title: str, hint: str = "", *children) -> html.Div:
    """A titled block of content.

    `hint` is one line of orientation under the title. It should say what the
    chart shows or how to read it, not restate the title.
    """
    head = [html.H2(title)]
    if hint:
        head.append(html.P(hint, className="hint"))
    return html.Div(className="panel", children=head + list(children))


def callout(*children) -> html.Div:
    """A tinted note for a caveat the reader needs before trusting a number."""
    return html.Div(className="note", children=list(children))


def subhead(text: str) -> html.H3:
    return html.H3(text)
