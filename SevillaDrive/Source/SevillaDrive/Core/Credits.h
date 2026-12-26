#pragma once

#include "CoreMinimal.h"

/** Atribuciones que exigen las licencias de los datos. Origen de cada fuente: Tools/geo/FUENTES.md. */
namespace Credits
{
	/** Aviso corto, siempre visible mientras se conduce por Sevilla. */
	const TCHAR* Notice();

	/** Texto completo de la pantalla de créditos. Las líneas vacías separan bloques. */
	TConstArrayView<const TCHAR*> Lines();
}
