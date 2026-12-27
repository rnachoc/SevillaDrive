#include "Core/Credits.h"

const TCHAR* Credits::Notice()
{
	return TEXT("© colaboradores de OpenStreetMap   H créditos");
}

TConstArrayView<const TCHAR*> Credits::Lines()
{
	static const TCHAR* const Text[] = {
		TEXT("CRÉDITOS"),
		TEXT(""),
		TEXT("Calles, río y puentes"),
		TEXT("Contiene información de OpenStreetMap, © colaboradores de OpenStreetMap, disponible bajo la"),
		TEXT("Open Database License (ODbL) 1.0: openstreetmap.org/copyright y opendatacommons.org/licenses/odbl"),
		TEXT(""),
		TEXT("Terreno"),
		TEXT("Obra derivada de MDT05 PNOA-LiDAR, CC-BY 4.0 scne.es (descargado en diciembre de 2026)"),
		TEXT(""),
		TEXT("Comprobación de posiciones"),
		TEXT("Ortofoto PNOA de máxima actualidad, junio de 2025, CC-BY 4.0 scne.es"),
		TEXT(""),
		TEXT("Volúmenes de edificios"),
		TEXT("Elaboración propia a partir de datos de la Dirección General del Catastro de agosto de 2026,"),
		TEXT("transformados. No tienen valor oficial."),
		TEXT("Alturas: obra derivada del MDS normalizado, LiDAR PNOA, CC-BY 4.0 scne.es (descargado en diciembre de 2026)"),
		TEXT(""),
		TEXT("Arbolado"),
		TEXT("Inventario municipal: Servicio de Parques y Jardines. IDE.Sevilla. Ayuntamiento de Sevilla, CC BY-NC 4.0"),
		TEXT(""),
		TEXT("Bordillos, marcas viales y mobiliario"),
		TEXT("Elaboración propia a partir de la cartografía 1:1.000 de la Gerencia de Urbanismo de Sevilla"),
		TEXT(""),
		TEXT("Texturas"),
		TEXT("Poly Haven, CC0"),
		TEXT(""),
		TEXT("Motor"),
		TEXT("SevillaDrive uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc."),
		TEXT("in the United States of America and elsewhere. Unreal® Engine, Copyright 1998 - 2026, Epic Games, Inc."),
		TEXT("All rights reserved."),
		TEXT(""),
		TEXT("H  volver")
	};
	return Text;
}
