import React from 'react';
import Head from '@docusaurus/Head';
import Palco from '@site/src/components/Palco';

/** O palco fica fora das rotas: um canvas só, que sobrevive à troca de página. */
export default function Root({children}) {
  return (
    <>
      {/* Sem JavaScript ninguém marca o tema, e os títulos sairiam escuros. */}
      <Head>
        <html data-theme="dark" />
      </Head>
      <Palco />
      {children}
    </>
  );
}
