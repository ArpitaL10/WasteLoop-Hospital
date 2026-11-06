from models import Department, WasteBatch
from extensions import db


def _batch_query(hospital_id=None):
    query = WasteBatch.query

    if hospital_id is not None:
        query = query.join(
            Department,
            WasteBatch.department_id == Department.id
        ).filter(Department.hospital_id == hospital_id)

    return query


def find_representative(batch_id, hospital_id=None):
    batch = _batch_query(hospital_id).filter(
        WasteBatch.id == batch_id
    ).first()

    if batch is None:
        return None

    if batch.group_representative_id is None:
        batch.group_representative_id = batch.id
        db.session.commit()
        return batch.id

    current = batch
    path = []

    while current.group_representative_id != current.id:
        path.append(current)
        representative = _batch_query(hospital_id).filter(
            WasteBatch.id == current.group_representative_id
        ).first()

        if representative is None:
            # Never follow or trust a DSU parent outside the tenant boundary.
            current.group_representative_id = current.id
            break

        current = representative

    root_id = current.id

    for item in path:
        item.group_representative_id = root_id

    if path:
        db.session.commit()

    return root_id


def union(batch_id_a, batch_id_b, hospital_id=None):
    root_a = find_representative(batch_id_a, hospital_id=hospital_id)
    root_b = find_representative(batch_id_b, hospital_id=hospital_id)

    if root_a is None or root_b is None:
        return None

    if root_a == root_b:
        return root_a

    root_a_batch = _batch_query(hospital_id).filter(
        WasteBatch.id == root_a
    ).first()
    root_b_batch = _batch_query(hospital_id).filter(
        WasteBatch.id == root_b
    ).first()

    if root_a_batch is None or root_b_batch is None:
        return None

    if root_a_batch.id < root_b_batch.id:
        winner, loser = root_a_batch, root_b_batch
    else:
        winner, loser = root_b_batch, root_a_batch

    loser.group_representative_id = winner.id
    db.session.commit()

    return winner.id


def can_auto_union(batch_a, batch_b):
    return (
        batch_a.department_id == batch_b.department_id
        and batch_a.category_id == batch_b.category_id
        and batch_a.collection_cycle_id == batch_b.collection_cycle_id
    )


def maybe_union(new_batch, hospital_id=None):
    query = _batch_query(hospital_id)

    matches = query.filter(
        WasteBatch.id != new_batch.id,
        WasteBatch.department_id == new_batch.department_id,
        WasteBatch.category_id == new_batch.category_id,
        WasteBatch.collection_cycle_id == new_batch.collection_cycle_id,
    ).all()

    if not matches:
        if new_batch.group_representative_id != new_batch.id:
            new_batch.group_representative_id = new_batch.id
            db.session.commit()
        return new_batch.id

    root_id = find_representative(
        new_batch.id,
        hospital_id=hospital_id
    )

    for match in matches:
        if can_auto_union(new_batch, match):
            root_id = union(
                new_batch.id,
                match.id,
                hospital_id=hospital_id
            )

    return root_id


def get_group(batch_id, hospital_id=None):
    """Return all members of a DSU set within the requested tenant."""
    root_id = find_representative(batch_id, hospital_id=hospital_id)

    if root_id is None:
        return []

    group_ids = {root_id}
    frontier = [root_id]

    while frontier:
        children = _batch_query(hospital_id).filter(
            WasteBatch.group_representative_id.in_(frontier),
            WasteBatch.id.notin_(group_ids),
        ).all()

        frontier = [batch.id for batch in children]
        group_ids.update(frontier)

    return _batch_query(hospital_id).filter(
        WasteBatch.id.in_(group_ids)
    ).order_by(WasteBatch.id).all()


def get_all_groups(hospital_id=None):
    batches = _batch_query(hospital_id).order_by(WasteBatch.id).all()
    groups = {}

    for batch in batches:
        root_id = find_representative(
            batch.id,
            hospital_id=hospital_id
        )

        if root_id is not None:
            groups.setdefault(root_id, []).append(batch.id)

    return groups
