import React from 'react';
import Link from '@docusaurus/Link';
import {
  filterDocCardListItems,
  findFirstSidebarItemLink,
  useCurrentSidebarSiblings,
  useDocById,
} from '@docusaurus/plugin-content-docs/client';

function Item({item}) {
  const doc = useDocById(item.docId ?? undefined);
  const href = item.type === 'category' ? findFirstSidebarItemLink(item) : item.href;
  const descricao = item.description ?? doc?.description;
  return (
    <li>
      <Link to={href}>
        <b>{item.label}</b>
        {descricao && <span>{descricao}</span>}
      </Link>
    </li>
  );
}

function DaCategoria() {
  return <Lista items={useCurrentSidebarSiblings()} />;
}

function Lista({items}) {
  return (
    <ul className="lista-docs">
      {filterDocCardListItems(items).map((item) => (
        <Item key={item.docId ?? item.href ?? item.label} item={item} />
      ))}
    </ul>
  );
}

/**
 * Índice de uma categoria em lista, com título e resumo inteiros. O cartão do
 * Docusaurus cortava os dois e lia o dia do começo do rótulo ("16–22 dez")
 * como se fosse um emoji.
 */
export default function DocCardList({items}) {
  return items ? <Lista items={items} /> : <DaCategoria />;
}
