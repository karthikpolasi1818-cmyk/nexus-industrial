import type {Metadata} from "next";
import "./style.css";
export const metadata:Metadata={title:"NEXUS INDUSTRIAL",description:"Predictive maintenance command center"};
export default function Layout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
