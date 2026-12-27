# Uma roda na quina: dedução e escolhas de ensaio

## Dedução antes da comparação

**O que se limita é a partida na quina sob um binário puro.** Uma roda rígida de raio r está em repouso, com centro à altura r. A carga vertical constante W > 0 atua no centro. A reação do piso inferior acabou de se anular, logo também se anula sua capacidade de tracionar. Não há velocidade de chegada, empurrão do eixo, resistência ao rolamento, deformação ou segundo apoio. No limite quase-estático desprezam-se acelerações linear e angular. A quina é viva e 0 ≤ h < r.

1. Na ordem (z,y), a quina K = (0,h) dista r do centro C = (−d,r). Assim, d² = r² − (r−h)² = 2rh − h². Escreva s = (r−h)/r e c = d/r. Ambos são não negativos e c²+s² = 1.
2. A normal da quina para a roda é n = (−c,s) e a tangente no sentido da escalada é t = (s,c). Sejam N a reação normal e F a força tangencial assinada. A força de contato precisa equilibrar o peso, logo −Nc + Fs = 0 e Ns + Fc = W. Projetando, N = Ws, F = Wc.
3. O momento da normal em C é zero. A força tangencial se opõe ao giro motor, com braço r. O motor precisa fornecer |τ| = rF = Wd. Um limite de torque menor pode deter uma roda que tem aderência suficiente. Mais torque não aumenta o cone de atrito.
4. Coulomb exige |F| ≤ μN. Como s > 0, c/s ≤ μ equivale a 1−s² ≤ μ²s², ou s ≥ 1/√(1+μ²). Portanto **h* = r(1 − 1/√(1+μ²))**. A exigência é maior no início do arco, pois a subida aumenta s e diminui c. A igualdade é a fronteira, sem margem para acelerar. A fórmula prevê um limite ideal, sem garantir a travessia em tempo finito.
5. Como controles, μ = 0 dá h* = 0, μ = 1 dá h*/r = 1−1/√2 e μ crescente leva h* a r por baixo. Em h ≥ r o contato inicial é na parede e essa construção deixa de valer. O caso plano usa uma superfície contínua.
6. Se o eixo empurrar com P para +z, a resultante necessária passa a (−P,W). Segue N = Ws + Pc e F = Wc − Ps. Mesmo um apoio passivo que impeça recuo pode suprir P. A conta do 4×4 permite esse esforço do outro eixo. Colocar as rodas lado a lado numa tabela não torna equivalentes os dois problemas.

A base física é o [equilíbrio de forças e momentos](https://openstax.org/books/university-physics-volume-1/pages/12-1-conditions-for-static-equilibrium), com a geometria de `gdjolt/tools/degrau_quasiestatico.py` e a [restrição de Coulomb](https://github.com/jrouwe/JoltPhysics/blob/v5.6.0/Jolt/Physics/Constraints/ContactConstraintManager.h#L163-L171). A escolha de inércia usa o [disco homogêneo](https://openstax.org/books/university-physics-volume-1/pages/10-5-calculating-moments-of-inertia) como referência comum, inclusive na esfera simulada.

### O que seria evidência de atrito extra?

No plano livre YZ, sem amortecimento, o motor só fornece momento. Pelo [teorema do impulso](https://openstax.org/books/university-physics-volume-1/pages/9-2-impulse-and-collisions), o impulso resultante do contato é J = m(v após − v antes − g⃗Δt). Usar as velocidades do centro de massa, g⃗ = (0,−g) e a normal registrada naquele passo. Uma normal de sentido oposto deve ser invertida. Projetar Jn = J·n e Jt = J·t. Reportar o resíduo |Jt|−μJn, também dividido por WΔt para comparar subpassos. Não dividir por uma reação normal próxima de zero.

Para estimar o erro, guardar o resíduo sem contato em queda livre e com μ = 0, a dispersão das repetições e a mudança ao projetar na normal geométrica e na observada. Se o sinal do excesso depender dessas escolhas, abster-se. Um contato de múltiplos pontos no cilindro só permite falar da resultante projetada quando há uma normal comum. Um impulso de correção de posição não pode ser inferido do deslocamento como se fosse velocidade física. O [callback de contato](https://github.com/jrouwe/JoltPhysics/blob/v5.6.0/Jolt/Physics/Collision/ContactListener.h#L97-L99) ainda não conhece o impulso resolvido.

## Escolhas de ensaio

São suposições, sem valor de medição. Os demais parâmetros têm origem nos arquivos citados ou na dedução acima.

| Escolha e motivo | O que mudaria a decisão |
|---|---|
| Massa de 0,75 kg, largura de 69 mm, g = 9,81 m/s² e Iₓ = mr²/2 para as duas formas. Manter carga e inércia comparáveis evita misturar forma com aceleração angular. | Repetir com carga diferente e com as inércias nativas. Se o limite se deslocar, separar os resultados. |
| Matriz inteira na referência e no refinamento, contrastes individuais primeiro em μ = 0,4 e 1,0. São os extremos do histórico e cabem melhor na execução serial. | Cronometrar um piloto. Estender a qualquer μ com divergência. |
| Borda a 0,05 m/s, controles a 0,10 e 0,025 m/s, aceleração por 0,5r/v e teto de 2Wr. Reduzir partida brusca e deixar margem de torque. | Conferir saturação e repetir mais devagar se a fronteira se mover. |
| Referência de 8 subpassos, 30/6 iterações, cilindro e caixa com raio convexo zero. Isolar as mudanças de solver e os arredondamentos de 5 mm. | Examinar normais e penetração, comparar com a série refinada e com o controle arredondado. |
| Tolerância de 0,001r, margens de 0,1r, apoio por 0,1r/v, prazo de 3r/v prorrogável a 6r/v. Exigir passagem sustentada e acomodar velocidades diferentes. | Reclassificar trajetórias das pontas variando folga, duração e prazo. |
| Varrer 0° a 30° em passos de 1°. Exigir mais de 10 mm nos últimos 10 s e avanço nas duas metades. Reduzir falsos positivos de deriva. | Comparar cortes de 5 e 20 mm e trajetórias das traseiras. Publicar faixa quando a escolha importar. |
| Sondagem independente até as bordas de h/r, bisseção até 0,001r com teto de 20 divisões. Equilibrar custo e precisão relativa ao tamanho da roda. | Conferir com grade mais densa, repetição de pontas e profundidade real de contato. |
