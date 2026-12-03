REQUIRED_TASK_FIELDS = ("title", "description", "due_date", "priority")


def project_of(resource):
    return getattr(resource, "project", None) or resource


def is_member(user, resource) -> bool:
    return any(m.user_id == user.id for m in project_of(resource).members)


def is_owner(user, resource) -> bool:
    return project_of(resource).owner_id == user.id


def is_creator(user, task) -> bool:
    return task.created_by == user.id


def is_assignee(user, task) -> bool:
    return task.assignee_id is not None and task.assignee_id == user.id


def is_uploader(user, attachment) -> bool:
    return attachment.uploaded_by is not None and attachment.uploaded_by == user.id


def status_is_todo(user, task) -> bool:
    return task.status == "todo"


def has_assignee(user, task) -> bool:
    return task.assignee_id is not None


def has_required_fields(user, task) -> bool:
    return all(str(getattr(task, f, None) or "").strip() for f in REQUIRED_TASK_FIELDS)


CONDITIONS = {
    fn.__name__: fn
    for fn in (
        is_member,
        is_owner,
        is_creator,
        is_assignee,
        is_uploader,
        status_is_todo,
        has_assignee,
        has_required_fields,
    )
}
