(ns shop.cart
  (:require [clojure.string :as str]))

(def tax-rate 0.07)

(defn total
  "The price of everything in the cart, with tax."
  [cart]
  (let [subtotal (reduce + (map :price cart))]
    (* subtotal (+ 1 tax-rate))))

(defprotocol Printer
  (print-item [this item]))

(defn receipt [cart]
  (->> cart
       (map (fn [{:keys [name price]}]
              (str name ": " price)))
       (str/join "\n")))
