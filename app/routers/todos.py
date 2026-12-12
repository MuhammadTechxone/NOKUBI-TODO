from pathlib import Path
from typing import Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import TodoItem, TodoList, User

router = APIRouter()

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _get_owned_list(db: Session, list_id: int, user_id: int) -> TodoList:
    todo_list = (
        db.query(TodoList)
        .filter(TodoList.id == list_id, TodoList.user_id == user_id)
        .first()
    )
    if not todo_list:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="List not found")
    return todo_list


def _get_owned_item(db: Session, item_id: int, user_id: int) -> TodoItem:
    item = (
        db.query(TodoItem)
        .join(TodoList, TodoItem.list_id == TodoList.id)
        .filter(TodoItem.id == item_id, TodoList.user_id == user_id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    return item


def _render_dashboard(
    request: Request,
    db: Session,
    current_user: User,
    selected_list_id: Optional[int] = None,
    error: Optional[str] = None,
):
    rows = (
        db.query(
            TodoList,
            func.coalesce(
                func.sum(case((TodoItem.is_done.is_(False), 1), else_=0)),
                0,
            ).label("open_count"),
        )
        .outerjoin(TodoItem, TodoItem.list_id == TodoList.id)
        .filter(TodoList.user_id == current_user.id)
        .group_by(TodoList.id)
        .order_by(TodoList.created_at.asc(), TodoList.id.asc())
        .all()
    )

    lists_with_counts = [
        {"list": todo_list, "open_count": int(open_count)}
        for todo_list, open_count in rows
    ]

    selected_list: Optional[TodoList] = None
    if selected_list_id is not None:
        selected_list = _get_owned_list(db, selected_list_id, current_user.id)
    elif lists_with_counts:
        selected_list = lists_with_counts[0]["list"]

    items = []
    open_items_count = 0
    done_items_count = 0
    if selected_list is not None:
        items = (
            db.query(TodoItem)
            .join(TodoList, TodoItem.list_id == TodoList.id)
            .filter(TodoItem.list_id == selected_list.id, TodoList.user_id == current_user.id)
            .order_by(TodoItem.is_done.asc(), TodoItem.created_at.asc(), TodoItem.id.asc())
            .all()
        )
        open_items_count = sum(1 for item in items if not item.is_done)
        done_items_count = len(items) - open_items_count

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "user": current_user,
            "lists": lists_with_counts,
            "selected_list": selected_list,
            "items": items,
            "open_items_count": open_items_count,
            "done_items_count": done_items_count,
            "error": error,
        },
    )


@router.get("/")
def dashboard(
    request: Request,
    list_id: Optional[int] = None,
    error: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _render_dashboard(
        request=request,
        db=db,
        current_user=current_user,
        selected_list_id=list_id,
        error=error,
    )


@router.get("/lists/{list_id}")
def view_list(
    list_id: int,
    request: Request,
    error: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _render_dashboard(
        request=request,
        db=db,
        current_user=current_user,
        selected_list_id=list_id,
        error=error,
    )


@router.post("/lists")
def create_list(
    name: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    clean_name = name.strip()
    if not clean_name:
        msg = quote("List name cannot be empty.")
        return RedirectResponse(url=f"/?error={msg}", status_code=status.HTTP_303_SEE_OTHER)

    new_list = TodoList(name=clean_name, user_id=current_user.id)
    db.add(new_list)
    db.commit()
    db.refresh(new_list)
    return RedirectResponse(url=f"/lists/{new_list.id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/lists/{list_id}/rename")
def rename_list(
    list_id: int,
    name: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    todo_list = _get_owned_list(db, list_id, current_user.id)
    clean_name = name.strip()
    if not clean_name:
        msg = quote("List name cannot be empty.")
        return RedirectResponse(url=f"/lists/{todo_list.id}?error={msg}", status_code=status.HTTP_303_SEE_OTHER)

    todo_list.name = clean_name
    db.commit()
    return RedirectResponse(url=f"/lists/{todo_list.id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/lists/{list_id}/delete")
def delete_list(
    list_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    todo_list = _get_owned_list(db, list_id, current_user.id)
    db.delete(todo_list)
    db.commit()
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/lists/{list_id}/items")
def create_item(
    list_id: int,
    text: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    todo_list = _get_owned_list(db, list_id, current_user.id)
    clean_text = text.strip()
    if not clean_text:
        msg = quote("Task text cannot be empty.")
        return RedirectResponse(url=f"/lists/{todo_list.id}?error={msg}", status_code=status.HTTP_303_SEE_OTHER)

    item = TodoItem(text=clean_text, list_id=todo_list.id, is_done=False)
    db.add(item)
    db.commit()
    return RedirectResponse(url=f"/lists/{todo_list.id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/items/{item_id}/toggle")
def toggle_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = _get_owned_item(db, item_id, current_user.id)
    item.is_done = not item.is_done
    db.commit()
    return RedirectResponse(url=f"/lists/{item.list_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/items/{item_id}/edit")
def edit_item(
    item_id: int,
    text: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = _get_owned_item(db, item_id, current_user.id)
    clean_text = text.strip()
    if not clean_text:
        msg = quote("Task text cannot be empty.")
        return RedirectResponse(url=f"/lists/{item.list_id}?error={msg}", status_code=status.HTTP_303_SEE_OTHER)

    item.text = clean_text
    db.commit()
    return RedirectResponse(url=f"/lists/{item.list_id}", status_code=status.HTTP_303_SEE_OTHER)


@router.post("/items/{item_id}/delete")
def delete_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = _get_owned_item(db, item_id, current_user.id)
    list_id = item.list_id
    db.delete(item)
    db.commit()
    return RedirectResponse(url=f"/lists/{list_id}", status_code=status.HTTP_303_SEE_OTHER)
