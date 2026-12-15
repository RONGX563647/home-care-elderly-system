"""社区网格 —— HTTP 接口层。

路由前缀 ``/eldercare/community``，权限标识 ``module_eldercare:community:*``。
控制器只做「取参 → 调 Service → 包响应」，不写业务规则，也不接触 ORM 对象。
"""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query, Security, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_schema import AuthSchema, PageResultSchema, PaginationQueryParam
from app.core.dependencies import AuthPermission, db_getter
from app.core.router_class import OperationLogRoute

from .schema import (
    CommunityCreateSchema,
    CommunityOutSchema,
    CommunityQueryParam,
    CommunityUpdateSchema,
)
from .service import CommunityService

CommunityRouter = APIRouter(route_class=OperationLogRoute, prefix="/community", tags=["居家养老-社区网格"])


@CommunityRouter.get("/detail/{id}", summary="获取社区网格详情", response_model=ResponseSchema[CommunityOutSchema])
async def get_community_detail_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:community:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
) -> JSONResponse:
    result_dict: CommunityOutSchema = await CommunityService(auth, db).detail(id=id)
    return SuccessResponse(data=result_dict, msg="获取社区网格详情成功")


@CommunityRouter.get(
    "/detail-by-code/{community_id}",
    summary="按业务码获取社区网格详情",
    response_model=ResponseSchema[CommunityOutSchema],
)
async def get_community_by_code_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:community:detail"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    community_id: Annotated[str, Path(description="社区网格业务码", max_length=32)],
) -> JSONResponse:
    result_dict: CommunityOutSchema = await CommunityService(auth, db).detail_by_code(code=community_id)
    return SuccessResponse(data=result_dict, msg="获取社区网格详情成功")


@CommunityRouter.get("/list", summary="分页查询社区网格", response_model=ResponseSchema[PageResultSchema[CommunityOutSchema]])
async def get_community_list_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:community:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[CommunityQueryParam, Query()],
) -> JSONResponse:
    result_dict: PageResultSchema[CommunityOutSchema] = await CommunityService(auth, db).page(
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result_dict, msg="查询社区网格列表成功")


@CommunityRouter.get("/all", summary="查询社区网格全量列表", response_model=ResponseSchema[list[CommunityOutSchema]])
async def get_community_all_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:community:query"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    search: Annotated[CommunityQueryParam, Query()],
) -> JSONResponse:
    result_list: list[CommunityOutSchema] = await CommunityService(auth, db).get_list(search=search)
    return SuccessResponse(data=result_list, msg="查询社区网格列表成功")


@CommunityRouter.post(
    "/create",
    status_code=status.HTTP_201_CREATED,
    summary="创建社区网格",
    response_model=ResponseSchema[CommunityOutSchema],
)
async def create_community_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:community:create"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    data: Annotated[CommunityCreateSchema, Body(description="社区网格创建参数")],
) -> JSONResponse:
    result_dict: CommunityOutSchema = await CommunityService(auth, db).create(data=data)
    return SuccessResponse(data=result_dict, msg="创建社区网格成功")


@CommunityRouter.put("/update/{id}", summary="修改社区网格", response_model=ResponseSchema[CommunityOutSchema])
async def update_community_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:community:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    id: Annotated[int, Path(description="主键ID", ge=1)],
    data: Annotated[CommunityUpdateSchema, Body(description="社区网格修改参数")],
) -> JSONResponse:
    result_dict: CommunityOutSchema = await CommunityService(auth, db).update(id=id, data=data)
    return SuccessResponse(data=result_dict, msg="修改社区网格成功")


@CommunityRouter.delete("/delete", summary="删除社区网格", response_model=ResponseSchema[None])
async def delete_community_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:community:delete"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await CommunityService(auth, db).delete(ids=ids)
    return SuccessResponse(msg="删除社区网格成功")


@CommunityRouter.patch("/restore", summary="恢复社区网格", response_model=ResponseSchema[None])
async def restore_community_controller(
    auth: Annotated[AuthSchema, Security(AuthPermission(["module_eldercare:community:update"]))],
    db: Annotated[AsyncSession, Depends(db_getter)],
    ids: Annotated[list[int], Body(description="主键ID列表")],
) -> JSONResponse:
    await CommunityService(auth, db).restore(ids=ids)
    return SuccessResponse(msg="恢复社区网格成功")
