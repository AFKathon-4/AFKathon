"""Import reviewed catalog graphs into PostgreSQL."""

from sqlalchemy import Integer, String
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.knowledge.catalog import catalog, checked_dag, target_graph
from app.shared import db
from app.shared.contracts import Graph


class Base(DeclarativeBase):
    pass


class KnowledgeGraph(Base):
    __tablename__ = "knowledge_graphs"

    graph_id: Mapped[str] = mapped_column(String, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, primary_key=True)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)


def import_graph(session: Session, graph: Graph) -> bool:
    dag = checked_dag(graph.nodes, graph.edges)
    if graph.target_id not in dag:
        raise ValueError("Graph target is missing")

    payload = graph.model_dump(mode="json", by_alias=True)
    statement = insert(KnowledgeGraph).values(
        graph_id=graph.graph_id, version=graph.version, payload=payload,
    ).on_conflict_do_nothing().returning(KnowledgeGraph.graph_id)
    if session.scalar(statement) is not None:
        return True

    existing = session.get(KnowledgeGraph, (graph.graph_id, graph.version))
    if existing is None or existing.payload != payload:
        raise ValueError(f"Graph version conflict for {graph.graph_id} v{graph.version}")
    return False


def main() -> None:
    nodes, edges = catalog()
    for session in db.session():
        with session.begin():
            inserted = sum(import_graph(session, target_graph(node.id, nodes, edges)) for node in nodes)
    print(f"Inserted {inserted} of {len(nodes)} knowledge graphs.")


if __name__ == "__main__":
    main()
