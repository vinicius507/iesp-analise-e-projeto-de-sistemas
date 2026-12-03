-- As acomodações saem antes, porque bloqueiam a exclusão do tipo.
DELETE FROM acomodacoes
WHERE numero IN ('101', '102', '103', '104', '201', '202', '203', '204', '301', '302');

-- As amenidades saem junto, por cascata.
DELETE FROM tipos_acomodacao WHERE codigo IN ('duna', 'mare', 'terraco');
