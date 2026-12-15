"""监管检查 —— 服务层。"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.base_schema import AuthSchema
from app.core.exceptions import CustomException
from app.modules.eldercare.base.service import EldercareService, Reference
from app.modules.eldercare.provider.model import ProviderModel

from .crud import SupervisionCRUD
from .model import SupervisionModel
from .schema import SupervisionCreateSchema, SupervisionOutSchema, SupervisionUpdateSchema


class SupervisionService(
    EldercareService[SupervisionModel, SupervisionCreateSchema, SupervisionUpdateSchema, SupervisionOutSchema]
):
    """监管检查服务。

    分页、关键字检索、编号唯一性与引用完整性校验都在 ``EldercareService``
    里完成，这里声明本表的业务码、可检索列与被引用的上游表。
    """

    def __init__(self, auth: AuthSchema, db: AsyncSession) -> None:
        super().__init__(
            auth,
            db,
            crud=SupervisionCRUD(auth, db),
            out_schema=SupervisionOutSchema,
            code_field="id",
            search_columns=('provider_id', 'inspector'),
            references=(
                Reference("provider_id", ProviderModel, "服务商"),
            ),
        )

    # ── 手写业务规则以下由开发者维护，生成器只追加、不覆盖 ──

    #: 结论 → 必须进入整改流程的情形
    NEED_RECTIFY = (1, 2)  # 基本合格 / 不合格

    async def before_create(self, data: SupervisionCreateSchema) -> None:
        """创建校验：不合格必须有整改期限与问题描述，合格不应挂整改。

        与更新路径共用 ``_check_rectify``：检查记录也可以直接以「已闭环」录入
        （线下已完成整改后补录），这条自洽性不能在创建时缺席。
        """
        await super().before_create(data)
        self._check_rectify(data.result, data.status, data.rectify_date, data.issue_desc)

    async def before_update(self, id: int, data: SupervisionUpdateSchema, existing: SupervisionModel) -> None:
        """更新校验：结论与整改字段仍须自洽；闭环必须有整改期限。"""
        await super().before_update(id, data, existing)
        submitted = self.submitted(data)
        row = self.merged(existing, submitted, ("result", "status", "rectify_date", "issue_desc"))
        self._check_rectify(row["result"], row["status"], row["rectify_date"], row["issue_desc"])

    @classmethod
    def _check_rectify(cls, result: int, status: int, rectify_date, issue_desc: str | None) -> None:
        if result == 2:
            if rectify_date is None:
                raise CustomException(msg="结论为不合格的检查必须设定整改期限")
            if not issue_desc:
                raise CustomException(msg="结论为不合格的检查必须填写问题描述")
        elif result not in cls.NEED_RECTIFY and status == 1:
            # 「合格」没有整改可做，停在「整改中(1)」就是流程走错了。但归档(2)
            # 是正常终点 —— 种子数据里绝大多数合格检查都以已闭环录入，把状态
            # 2 也拦掉会让这类历史数据全部写不进去。
            raise CustomException(msg="结论为合格的检查不应进入整改流程")
        # 闭环意味着整改已验收，必须能算出「整改及时率」——没有期限就算不出来。
        # 只有需要整改的结论才走到这一步；合格检查的「闭环」是归档，不是整改。
        if status == 2 and result in cls.NEED_RECTIFY and rectify_date is None:
            raise CustomException(msg="已闭环的检查必须有整改期限（用于计算整改及时率）")
