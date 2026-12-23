import React from 'react';
import {useDoc} from '@docusaurus/plugin-content-docs/client';
import DocItemPaginator from '@theme/DocItem/Paginator';
import DocVersionBanner from '@theme/DocVersionBanner';
import DocVersionBadge from '@theme/DocVersionBadge';
import DocItemFooter from '@theme/DocItem/Footer';
import DocItemTOCMobile from '@theme/DocItem/TOC/Mobile';
import DocItemTOCDesktop from '@theme/DocItem/TOC/Desktop';
import DocItemContent from '@theme/DocItem/Content';
import DocBreadcrumbs from '@theme/DocBreadcrumbs';
import ContentVisibility from '@theme/ContentVisibility';
import Percurso from '@site/src/components/Percurso';
import Sumario from '@site/src/components/Sumario';

/**
 * Layout do Docusaurus 3.10 com três mudanças: coluna de leitura estreita, o
 * sumário dos dossiês (Sumario) e o progresso de leitura (Percurso). Ao subir a
 * versão do Docusaurus, comparar com o original em theme-classic.
 */
export default function DocItemLayout({children}) {
  const {metadata, frontMatter, toc} = useDoc();
  const temToc = !frontMatter.hide_table_of_contents && toc.length > 0;
  return (
    <div className="leitura">
      <Percurso />
      <div className="leitura-texto">
        <ContentVisibility metadata={metadata} />
        <DocVersionBanner />
        <article>
          <DocBreadcrumbs />
          <DocVersionBadge />
          {temToc && <DocItemTOCMobile />}
          <DocItemContent>{children}</DocItemContent>
          <DocItemFooter />
        </article>
        <DocItemPaginator />
      </div>
      <div className="leitura-sumario">{temToc ? <DocItemTOCDesktop /> : <Sumario key={metadata.id} />}</div>
    </div>
  );
}
