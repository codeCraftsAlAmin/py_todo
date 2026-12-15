import uuid

from fastapi_pagination import Page, Params

from ..config.exceptions import TodoNotFound
from ..models.todos_model import Todo
from ..repositories.todo_repository import TodoRepository
from ..schemas.todos_schema import TodoCreate, TodoResponse, UpdateTodo
from ..utils.cache_service import (
    delete_cache_by_pattern,
    delete_cache_keys,
    get_or_set_cache,
    my_todos_cache_key,
    single_todo_cache_key,
)


class TodoService:
    def __init__(self, todo_repo: TodoRepository):
        self.todo_repo = todo_repo

    async def get_own_todos(self, id: uuid.UUID, params: Params) -> Page[TodoResponse]:
        key = my_todos_cache_key(user_id=id, page=params.page, size=params.size)

        async def _fetch_from_db() -> dict:
            todo = await self.todo_repo.own_todos(id=id, params=params)
            validate_todo = Page[TodoResponse].model_validate(todo)
            return validate_todo.model_dump(mode="json")

        cached = await get_or_set_cache(key=key, ttl_seconds=60, fetcher=_fetch_from_db)
        return Page[TodoResponse].model_validate(cached)

    async def find_by_id(self, id: uuid.UUID, user_id: uuid.UUID) -> TodoResponse:

        key = single_todo_cache_key(todo_id=id, user_id=user_id)

        async def _fetch_single_todo() -> dict:
            todo = await self.todo_repo.find(id=id, user_id=user_id)
            if todo is None:
                raise TodoNotFound(id=id)

            validate_todo = TodoResponse.model_validate(todo)
            return validate_todo.model_dump(mode="json")

        cached = await get_or_set_cache(
            key=key, ttl_seconds=120, fetcher=_fetch_single_todo
        )
        return TodoResponse.model_validate(cached)

    async def create_todo(self, user_id: uuid.UUID, todo_payload: TodoCreate) -> Todo:

        todo = todo_payload.model_dump()
        todo["user_id"] = user_id

        todo_data = Todo(**todo)

        created_todo = await self.todo_repo.create(todo_data)
        """
        pagination and list count changes after createing a new todo so must delete the old entire my-todo cache
        """
        await delete_cache_by_pattern(f"cache:todos:user:{user_id}:*")
        return created_todo

    async def delete_todo(self, id: uuid.UUID, user_id: uuid.UUID):
        todo = await self.todo_repo.find(id=id, user_id=user_id)

        if todo is None:
            raise TodoNotFound(id=id)

        await self.todo_repo.delete(todo=todo)
        """
        it changes certain todo's data and the entire my-todo list that's why must use thse two operations
        """
        await delete_cache_by_pattern(f"cache:todos:user:{user_id}:*")
        await delete_cache_keys(single_todo_cache_key(todo_id=id, user_id=user_id))

    async def update_todo(
        self, id: uuid.UUID, payload: UpdateTodo, user_id: uuid.UUID
    ) -> Todo:
        todo = await self.todo_repo.find(id=id, user_id=user_id)

        if todo is None:
            raise TodoNotFound(id=id)

        updated_data = payload.model_dump(exclude_unset=True)

        for key, value in updated_data.items():
            setattr(todo, key, value)

        updated_todo = await self.todo_repo.update(todo_data=todo)
        await delete_cache_by_pattern(f"cache:todos:user:{user_id}:*")
        await delete_cache_keys(single_todo_cache_key(todo_id=id, user_id=user_id))
        return updated_todo
