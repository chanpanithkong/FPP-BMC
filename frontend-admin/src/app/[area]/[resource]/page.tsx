import { Suspense } from "react";
import { notFound } from "next/navigation";
import { ResourcePage } from "@/components/resource-page";
import { RESOURCES } from "@/lib/resources";

export const dynamicParams = false;

export function generateStaticParams() {
  return Object.keys(RESOURCES).map((k) => ({ area: k.split("/")[0], resource: k.split("/")[1] }));
}

export default async function Page({ params }: { params: Promise<{ area: string; resource: string }> }) {
  const { area, resource } = await params;
  const key = `${area}/${resource}`;
  if (!RESOURCES[key]) notFound();
  return (
    <Suspense>
      <ResourcePage key={key} configKey={key} />
    </Suspense>
  );
}
