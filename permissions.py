from typing import Dict,List,Set

class MockPermissionService:
    def __init__(self):
        # 储存用户拥有的标签（权限）
        self.user_permissions: Dict[str, Set[str]] = {}
        # 储存那些文档明确允许那些用户访问
        self.document_access: Dict[str, Set[str]] = {}
        # 初始化测试用户的权限规则
        self._initialize_default_rules()

    def _initialize_default_rules(self):
        # 定义alice是a组的核心工程师（只能看project alpha的源码）
        self.user_permissions["alice"] = {"project:Alpha-Code"}
        # 定义bob是b组的维护工程师（只能看project Beta的源码）
        self.user_permissions["bob"] = {"project:Beta-Code"}
        # 定义Peter是总工程师（拥有“*”通配符，全权限开放）
        self.user_permissions["peter"] = {"project:*"}

    def set_document_access(self, username: str, doc_id: str, allowed: bool):
        """主動動態綁定：某工程師對某份核心檔案 ID 的特殊訪問權限"""
        if username not in self.document_access:
            self.document_access[username] = set()

        if allowed:
            self.document_access[username].add(doc_id)
        else:
            self.document_access[username].discard(doc_id)

    def can_access_document(self,username: str,doc_id: str,doc_metadata: dict) -> bool:
        user_tags = self.user_permissions.get(username,set())
        if "project:*" in user_tags:
            return True

        user_allowed_docs = self.document_access.get(username,set())
        if doc_id in user_allowed_docs:
            return True

        if doc_metadata and "project" in doc_metadata:
            required_tag = f"project:{doc_metadata.get('project')}"
            if required_tag in user_tags:
                return True

        return False

