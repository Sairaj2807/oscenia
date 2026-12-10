import { useParams } from 'react-router-dom'
import { CATEGORIES } from '../data/site'
import NotFound from './NotFound'
import Services from './Services'

// /categories/:category: the Services page, showing only the events of one category. The address
// is one of CATEGORIES; anything else is a 404.
export default function Category() {
  const { category } = useParams()
  const index = CATEGORIES.indexOf(category)
  if (index < 0) return <NotFound />
  return <Services key={index} category={index} />
}
